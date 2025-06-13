# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import threading

from glimmer.common.aio.suspend_resume import SuspendResumeHelper

from .actions import HandlerAction, action, ishandleraction, suspend_action
from .types import IEvent


def test_plain_action_handler():
    called = threading.Event()

    @action
    def plain_action():
        called.set()
        return "plain result"

    suspender = SuspendResumeHelper[HandlerAction, IEvent, str](plain_action(), loop="new")

    value = suspender.step_expect_suspend()
    assert ishandleraction(value, name="plain_action:enter")

    value = suspender.step_expect_suspend(value.continue_event)
    assert ishandleraction(value, name="plain_action:suspend")
    assert not called.is_set(), "suspend should happen before the handler is called"

    value = suspender.step_expect_suspend(value.continue_event)
    assert ishandleraction(value, name="plain_action:exit")
    assert called.is_set(), "handler should be called after resuming from suspend"

    result = suspender.step_expect_return(value.continue_event)
    assert result == "plain result"


def test_generator_action_handler():
    entered = threading.Event()

    @action
    def generator_action():
        entered.set()
        yield
        yield "custom"
        return "generator result"

    suspender = SuspendResumeHelper[HandlerAction, IEvent, str](generator_action(), loop="new")

    value = suspender.step_expect_suspend()
    assert ishandleraction(value, name="generator_action:enter")
    assert not entered.is_set(), "generator handler should not have been called until after enter"

    value = suspender.step_expect_suspend(value.continue_event)
    assert ishandleraction(value, name="generator_action:suspend")
    assert entered.is_set(), "generator handler should have been entered before suspend"

    value = suspender.step_expect_suspend(value.continue_event)
    assert ishandleraction(value, name="generator_action:custom")

    value = suspender.step_expect_suspend(value.continue_event)
    assert ishandleraction(value, name="generator_action:exit")

    result = suspender.step_expect_return(value.continue_event)
    assert result == "generator result"


def test_async_action_handler():
    entered = threading.Event()

    @action
    async def async_action():
        entered.set()
        await suspend_action()
        await suspend_action(state="custom")
        return "async result"

    suspender = SuspendResumeHelper[HandlerAction, IEvent, str](async_action(), loop="new")

    value = suspender.step_expect_suspend()
    assert ishandleraction(value, name="async_action:enter")
    assert not entered.is_set(), "async handler should not have been called until after enter"

    value = suspender.step_expect_suspend(value.continue_event)
    assert ishandleraction(value, name="async_action:suspend")
    assert entered.is_set(), "async handler should have been entered before suspend"

    value = suspender.step_expect_suspend(value.continue_event)
    assert ishandleraction(value, name="async_action:custom")

    value = suspender.step_expect_suspend(value.continue_event)
    assert ishandleraction(value, name="async_action:exit")

    result = suspender.step_expect_return(value.continue_event)
    assert result == "async result"
