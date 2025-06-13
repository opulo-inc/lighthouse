# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Builds on the basic workflow functionality to allow easily using functions to handle actions."""

from __future__ import annotations

import functools
import inspect
from collections.abc import Callable, Generator
from contextvars import ContextVar
from dataclasses import dataclass, field
from types import CoroutineType
from typing import Any, TypeGuard, cast

from .base_runner import BaseRunner, suspend
from .types import IAction, IEvent

type PlainHandler[**P, R] = Callable[P, R]
type GeneratorHandler[**P, R] = Callable[P, Generator[None, None, R]]
type AsyncHandler[**P, R] = Callable[P, CoroutineType[R, Any, Any]]
type ActionHandler[**P, R] = AsyncHandler[P, R] | GeneratorHandler[P, R] | PlainHandler[P, R]


type _DecoratedHandler[**P, R] = Callable[P, CoroutineType[R, Any, Any]]


def action[**P, T](func: ActionHandler[P, T]) -> _DecoratedHandler[P, T]:
    @functools.wraps(func)
    async def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
        return await _invoke_handler(func, *args, **kwargs)

    return wrapper


async def suspend_action(*, state: str | None = None) -> IEvent:
    function_name = _handler_context.get().name
    if state is None:
        state = "suspend"

    action = HandlerAction(function_name=function_name, state=state)
    event = await suspend(action)

    if not ishandlerevent(event, name=action.continue_event.name):
        msg = f"Expected event to be {action.continue_event.name!r} got {event!r}"
        raise ValueError(msg)

    return event


def step_and_run_handlers(
    runner: BaseRunner, initial_event: HandlerAction | HandlerEvent | IEvent | None = None
) -> Generator[HandlerAction]:
    if isinstance(initial_event, HandlerAction):
        initial_event = initial_event.continue_event

    while True:
        action = runner.step(initial_event)

        match action:
            case None:
                return None
            case HandlerAction():
                initial_event = action.continue_event
                yield action
                continue
            case _:
                msg = f"Unexpected non-function action {action!r} in workflow"
                raise ValueError(msg)


@dataclass(kw_only=True)
class HandlerEvent(IEvent):
    name: str = field(init=False)
    function_name: str
    state: str
    context: dict[str, Any] | None = None

    def __post_init__(self):
        self.name = f"{self.function_name}:{self.state}"


@dataclass(kw_only=True)
class HandlerAction(IAction):
    name: str = field(init=False)
    function_name: str
    state: str = "enter"
    context: dict[str, Any] | None = None

    continue_event: HandlerEvent = field(init=False)

    def __post_init__(self):
        self.name = f"{self.function_name}:{self.state}"
        self.continue_event = HandlerEvent(function_name=self.function_name, state=self.state)


def ishandleraction(action: Any, *, name: str | None = None) -> TypeGuard[HandlerAction]:
    if not isinstance(action, HandlerAction):
        return False
    if name is not None and action.name != name:  # noqa: SIM103
        return False
    return True


def ishandlerevent(event: Any, *, name: str | None = None) -> TypeGuard[HandlerEvent]:
    if not isinstance(event, HandlerEvent):
        return False
    if name is not None and event.name != name:  # noqa: SIM103
        return False
    return True


def ishandlereventoraction(item: Any, *, name: str | None = None) -> TypeGuard[HandlerEvent | HandlerAction]:
    return ishandlerevent(item, name=name) or ishandleraction(item, name=name)


#
# Internals
#


@dataclass
class _HandlerContext:
    name: str


_handler_context: ContextVar[_HandlerContext] = ContextVar("_handler_context")


async def _invoke_handler[**P, R](
    handler: ActionHandler[P, R],
    *args: P.args,
    **kwargs: P.kwargs,
) -> R:
    context = _HandlerContext(name=handler.__name__)
    _handler_context.set(context)

    await suspend_action(state="enter")

    try:
        # Async action functions are called with await. They should call suspend_action() themselves.
        if inspect.iscoroutinefunction(handler):
            return await handler(*args, **kwargs)

        # Generator action functions are iterated and suspend() is called after each yield.
        if inspect.isgeneratorfunction(handler):
            gen = None
            try:
                gen = handler(*args, **kwargs)
                while True:
                    state_value = next(gen)
                    await suspend_action(state=state_value)
            except StopIteration as e:
                return e.value
            finally:
                if gen is not None:
                    gen.close()

        # Regular functions are handled by calling suspend() first, then calling the function directly.
        handler = cast(PlainHandler[P, R], handler)
        await suspend_action()
        return handler(*args, **kwargs)

    finally:
        await suspend_action(state="exit")
