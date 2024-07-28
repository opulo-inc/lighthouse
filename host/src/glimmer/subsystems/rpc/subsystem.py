# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import functools
import time
from typing import Any

from aiohttp import web

from glimmer.common import logging
from glimmer.common.aio.periodic import call_periodically
from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.fura import Fura, IServiceContext
from glimmer.common.fura.types import IEventMiddleware
from glimmer.common.jsonrpc import JSONRPCHandler, Request, Router
from glimmer.common.jsonrpc.messages import Notification
from glimmer.common.system_info import system_info
from glimmer.common.web.runner import WebAppRunner
from glimmer.common.web.websocket import ConnectionManager

HEARTBEAT_INTERVAL = 30
log = logging.bind(prefix="rpc")


class RPCServerSubsystem:
    router: Router
    _manager: ConnectionManager[JSONRPCHandler]
    _http_app: web.Application
    _http_runner: WebAppRunner
    _http_thread: RunnerThread
    _shutting_down: bool = False

    def __init__(self):
        super().__init__()
        self.router = Router()
        self._manager = ConnectionManager()
        self._http_app = web.Application()
        _ = self._http_app.add_routes(
            [
                web.get("/rpc", self._handle_connection),
            ]
        )
        self._http_runner = WebAppRunner(self._http_app, log=log)

        async def _http_thread_fn():
            await self._http_runner()

        self._http_thread = RunnerThread(
            _http_thread_fn,
            name="rpc-server",
        )

    def get_methods(self):
        return {k: v.schema() for k, v in self.router.methods.items()}

    async def _handle_connection(self, request: web.Request):
        conn = self._manager.create(
            request=request,
            handler=JSONRPCHandler(self.router),
        )
        return await conn.handle()

    def start(self):
        if self._http_thread.is_alive:
            return self._http_thread

        self._http_thread.start()

        async def wait_for_ready():
            _ = await self._http_runner.ready.wait()
            log.debug("serving thread started")
            log.debug(f"available methods: {", ".join(self.router.methods.keys())}")

        self._http_thread.run_in_loop(wait_for_ready())

        async def spawn_heartbeat():
            _ = call_periodically(HEARTBEAT_INTERVAL, self._notify_heartbeat)

        self._http_thread.run_in_loop(spawn_heartbeat())

        return self._http_thread

    def stop(self):
        if self._http_thread.stopped:
            return

        self._shutting_down = True
        self._http_thread.run_in_loop(self._manager.close_all())
        self._http_thread.stop()
        log.debug("serving thread stopped")

    def notify(self, req: Request):
        # There's two separate error cases to handle here:
        # If the subsystem is shutting down because it's been asked to,
        # such as when the application terminates, just ignore the request.
        if self._shutting_down:
            return

        # However, if the subsystem is *not* shutting down but the thread isn't
        # running due to a fatal error then raise an error.
        if self._http_thread.promise.rejected:
            msg = "Attempted notification after RPC thread failed"
            raise RuntimeError(msg) from self._http_thread.promise.error

        # Note: although send() is non-blocking, it's not threadsafe, and rather than
        # creating a bunch of tasks for each send call, we create one task to handle
        # calling send on every open connection.
        _ = self._http_thread.run_in_loop_future(self._deliver_notification(req))

    async def _deliver_notification(self, req: Request):
        for conn in self._manager.connections:
            conn.handler.send(req)

    async def _notify_heartbeat(self):
        self.notify(Request(method="rpc.heartbeat", params=dict(ts=time.monotonic())))


def _setup_fura_relay(fura: Fura, context: IServiceContext, subsystem: RPCServerSubsystem):
    # This all handles relaying between Fura and the RPC system. It maps RPC requests to Fura commands and Fura events
    # to RPC notifications.
    commands = fura.registered_commands()
    _relay_fura_commands(commands, context, subsystem.router)
    fura.add_event_middleware(_relay_fura_events(subsystem.notify))


def _relay_fura_commands(commands, context: IServiceContext, router: Router):
    for name, func in commands.items():
        proxy = _make_fura_command_rpc_proxy(context, name, func)
        router.register_function(proxy, name)


def _make_fura_command_rpc_proxy(context: IServiceContext, command_name: str, command_fn):
    @functools.wraps(command_fn)
    async def proxy(*args, **kwargs):
        return await context.execute_command(command_name, *args, **kwargs)

    return proxy


def _relay_fura_events(notify) -> IEventMiddleware:
    def relay_middleware(name: str, args: tuple[Any], kwargs: dict[str, Any]):
        notify(Notification(name, kwargs if kwargs else args))
        return name, args, kwargs

    return relay_middleware


def setup_subsystem(fura: Fura, context: IServiceContext):
    subsystem = RPCServerSubsystem()

    context.register_command("host.system_info", lambda: system_info())
    context.register_command("rpc.methods", subsystem.get_methods)

    def handle_start():
        # Note: this is done during the start event so that all other subsystems have been setup.
        _setup_fura_relay(fura, context, subsystem)
        _ = subsystem.start()

    context.listen("on_start", handle_start)
    context.listen("on_stop", lambda: subsystem.stop())
    # TODO: Handle thread errors.
    # Does it make sense to have the ThreadManager or some sort of central long-running task thing handle this?
