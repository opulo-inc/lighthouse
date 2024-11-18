# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import functools
from collections.abc import Callable
from types import MappingProxyType
from typing import Any

from glimmer.common.fura import CommandHandler, Fura, IEventMiddleware, IWorkerContext
from glimmer.common.jsonrpc import Request
from glimmer.common.jsonrpc._method import MethodFnType
from glimmer.common.jsonrpc.messages import Notification

type Notify = Callable[[Request], None]
type AddMethod = Callable[[MethodFnType, str], None]


def setup_bridge(*, fura: Fura, context: IWorkerContext, notify_fn: Notify, add_method: AddMethod):
    """Sets up relaying between JSON-RPC and Fura.

    It maps JSON-RPC requests to Fura commands and relays Fura events as JSON-RPC notifications.
    """
    commands = fura.registered_commands()
    setup_command_bridge(commands, context, add_method)
    fura.add_event_middleware(make_event_bridge_middleware(notify_fn))


def setup_command_bridge(
    commands: MappingProxyType[str, CommandHandler], context: IWorkerContext, add_method: AddMethod
):
    for name, func in commands.items():
        proxy = make_command_relay(context, name, func)
        add_method(proxy, name)


def make_command_relay(context: IWorkerContext, command_name: str, command_fn: Callable[..., Any]):
    @functools.wraps(command_fn)
    async def relay(*args, **kwargs):
        return await context.execute_command(command_name, *args, **kwargs)

    return relay


def make_event_bridge_middleware(notify_fn: Notify) -> IEventMiddleware:
    def relay_middleware(name: str, args: tuple[Any], kwargs: dict[str, Any]):
        notify_fn(Notification(name, kwargs if kwargs else args))
        return name, args, kwargs

    return relay_middleware
