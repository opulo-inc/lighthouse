# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import contextlib
from contextvars import ContextVar
from typing import Any

from glimmer.common.contextvars import use_contextvars, use_contextvars_decorator
from glimmer.common.threading.promise import Promise

from .types import IServiceContext, SimpleServiceContext

# TODO: This contextvar allows the global fire_event and execute_command helpers to work, but we actually need/want
# those?
#
# This is, however, a decent example and test of Fura's composability, since it adds significant functionality and
# behavior without needing to extend the Fura core.

_current_context: ContextVar[IServiceContext] = ContextVar("current_service_context")


def wrap_context(context: IServiceContext) -> IServiceContext:
    new_context = SimpleServiceContext(
        name=context.name,
        fire_event=context.fire_event,
        execute_command=context.execute_command,
        listen=None,
        register_command=None,
    )

    use_context_decorator = use_contextvars_decorator({_current_context: new_context})

    def register_command(name, handler):
        context.register_command(name, use_context_decorator(handler))

    new_context.register_command = register_command

    def listen(name, handler):
        context.listen(name, use_context_decorator(handler))

    new_context.listen = listen

    return new_context


@contextlib.contextmanager
def use_context(context):
    with use_contextvars({_current_context: context}):
        yield context


def current_context() -> IServiceContext:
    return _current_context.get()


def fire_event(name: str, *args, **kwargs) -> None:
    ctx = current_context()
    ctx.fire_event(name, *args, **kwargs)


def execute_command(name: str, *args, **kwargs) -> Promise[Any]:
    ctx = current_context()
    return ctx.execute_command(name, *args, **kwargs)
