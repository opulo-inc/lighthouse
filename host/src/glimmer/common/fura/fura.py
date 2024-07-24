# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""Global event and service bus, the beating heart of Glimmer.

Fura wrangles the complexity of having multiple, concurrent "processes" (in the computer science sense) that can
communicate with each other via message passing.

More concretely, Fura manages a set of *Services*. Each service runs in its own thread and services can communicate
with each other and the outside world via *events* and *commands*. Events and commands are similar, but distinct:

- Events are *one-to-many*, *unidirectional* messages. Multiple listeners can be attached to an event and these
  listeners are invoked asynchronously and possibly concurrently.
- Commands allow a service can "call" another service which can then return some value back to the original caller-
  basically asking the other thread to invoke some function.

Fura can be seen as an internal "RPC", so much so that it's possible to implement an actual RPC service that bridges
some network protocol (like JSON-RPC) to Fura events and commands.

Fura takes inspiration from several existing systems:

- [VSCode's Extension API], especially the `registerCommand` and `executeCommand` patterns. VSCode runs extensions in
  a seprate thread and they all communicate via message passing, which is exactly what Fura does.
- [Home Assistant's Events], as the `hass` application uses a big event bus for _all_ communication between its plethora
  of plugins and integrations **and** uses the same event bus for sending data to the Home Assistant frontend via RPC.

P.S.: *Fura* comes from old norse for "pine tree", as naming it Yggdrasil felt too on the nose and a little overdone.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from types import MappingProxyType
from typing import Literal

from glimmer.common import logging
from glimmer.common.threading.base import BaseThread
from glimmer.common.threading.deferred import AbstractDispatcher, SequentialDispatcher, create_dispatcher_thread
from glimmer.common.threading.promise import Promise

from .types import IServiceContext, SimpleServiceContext

log = logging.bind(prefix="fura")


class Fura:
    def __init__(self):
        super().__init__()
        self._services = []
        self._threads = _ThreadManager()

        self._event_sinks = []
        self._event_bus = _EventBus(lambda: [service.handle_event for service in self._services])
        self._threads.add(self._event_bus.thread)

        self.add_event_sink(self._event_bus.queue)

    def create_service_context(self, name) -> IServiceContext:
        # TODO: Should this live here? what if we want different kinds of contexts? different kinds of services (threaded/non-threaded)?

        dispatcher = SequentialDispatcher()
        service = _Service(dispatcher)

        self._services.append(service)

        # TODO: If this is done after start() is called, then this thread is never started. Should we warn/error/support
        # that?
        thread = create_dispatcher_thread(dispatcher, name=name)
        self._threads.add(thread)

        return SimpleServiceContext(
            name=name,
            listen=service.add_event_handler,
            register_command=service.add_command_handler,
            fire_event=self.fire_event,
            execute_command=self.execute_command,
        )

    def start(self):
        self._threads.start_all()

    def stop(self):
        self._threads.stop_all()

    def fire_event(self, name, *args, **kwargs):
        for sink in self._event_sinks:
            sink(name, *args, **kwargs)

    def execute_command(self, name, *args, **kwargs) -> Promise:
        for service in self._services:
            promise = service.handle_command(name, *args, **kwargs)
            if promise is not False:
                return promise

        promise = Promise()
        # TODO: Use custom exception
        promise.reject(RuntimeError(f"No command named {name} registered"))
        return promise

    def registered_commands(self):
        commands = {}

        for service in self._services:
            commands = commands | service.registered_commands()

        return MappingProxyType(commands)

    def add_event_sink(self, callback: Callable[..., None]):
        self._event_sinks.append(callback)


class _ThreadManager:
    def __init__(self):
        super().__init__()
        self._threads = set[BaseThread]()

    def add(self, thread):
        # TODO: Handle thread errors
        self._threads.add(thread)

    def remove(self, thread):
        self._threads.discard(thread)

    def start_all(self):
        for thread in self._threads:
            thread.start()

    def stop_all(self):
        for thread in self._threads:
            thread.stop()


class _EventBus:
    def __init__(self, get_handlers: Callable[[], Sequence]):
        super().__init__()
        self._get_handlers = get_handlers
        self._dispatcher = SequentialDispatcher()
        self.thread = create_dispatcher_thread(self._dispatcher, name="event-bus")

    def queue(self, name, *args, **kwargs):
        _ = self._dispatcher.defer(self._deliver, name, *args, **kwargs)

    def _deliver(self, name, *args, **kwargs):
        for handler in self._get_handlers():
            # TODO: Deliver sequentially?
            _ = handler(name, *args, **kwargs)


class _Service:
    """Encapsulates a service's dispatcher along with command and event listeners, allowing
    services to be easily found, added, or removed.

    This is used internally by both Fura and the ServiceContext and isn't intended to be used externally.
    """

    def __init__(self, dispatcher: AbstractDispatcher):
        super().__init__()
        self._dispatcher = dispatcher
        self._event_handlers = {}
        self._command_handlers = {}

    def add_event_handler(self, name, handler):
        handlers = self._event_handlers.setdefault(name, set())
        handlers.add(handler)
        # TODO: return disposer?

    def add_command_handler(self, name, handler):
        if name in self._command_handlers:
            msg = f"Handler for command '{name}' already registered."
            raise KeyError(msg)
        self._command_handlers[name] = handler

    def registered_commands(self):
        return MappingProxyType(self._command_handlers)

    def handle_event(self, name, *args, **kwargs):
        handlers = self._event_handlers.get(name, None)

        if not handlers:
            return None

        promises = []

        for handler in handlers:
            promise = self._dispatcher.defer(handler, *args, **kwargs)
            promises.append(promise)

        all_promises = Promise.all(*promises)

        # TODO: This provides *some* feedback when event handlers error, but should we do more?
        def handle_event_handler_error(p: Promise):
            if p.rejected:
                log.error("Exception in event handler", event_name=name, exc=p.error)

        all_promises.add_settled_callback(handle_event_handler_error)

        return all_promises

    def handle_command(self, name, *args, **kwargs) -> Literal[False] | Promise:
        handler = self._command_handlers.get(name, None)
        if handler is None:
            return False

        return self._dispatcher.defer(handler, *args, **kwargs)
