# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import gc
import warnings
from asyncio import InvalidStateError

import pytest

from .suspend_resume import SuspendResumeHelper, suspend


async def coro() -> str:
    value = await suspend("suspended value")
    return f"resumed with: {value}"


def test_basics():
    helper = SuspendResumeHelper[str, str, str](coro(), loop="new")

    assert not helper.started()
    assert not helper.done()
    assert not helper.cancelled()
    assert not helper.complete()
    assert not helper.suspended()

    value = helper.step()

    assert value == "suspended value"

    assert helper.started()
    assert not helper.done()
    assert not helper.cancelled()
    assert not helper.complete()
    assert helper.suspended()

    value = helper.step("resume value")

    assert value == "resumed with: resume value"

    assert helper.started()
    assert helper.done()
    assert not helper.cancelled()
    assert helper.complete()
    assert not helper.suspended()
    assert helper.result() == value


def test_step_with_value_not_suspended():
    helper = SuspendResumeHelper[str, str, str](coro(), loop="new")

    with pytest.raises(InvalidStateError, match="not suspended"):
        helper.step("resume value")

    assert helper.done()
    assert helper.cancelled()
    assert not helper.suspended()


def test_step_without_value_suspended():
    helper = SuspendResumeHelper[str, str, str](coro(), loop="new")
    helper.step()

    with pytest.raises(InvalidStateError, match="suspended"):
        helper.step()

    assert helper.done()
    assert helper.cancelled()
    assert not helper.suspended()


def test_step_expect_suspend_and_return():
    helper = SuspendResumeHelper[str, str, str](coro(), loop="new")

    value = helper.step_expect_suspend()
    assert value == "suspended value"

    value = helper.step_expect_return("resume value")
    assert value == "resumed with: resume value"

    assert helper.done()


def test_step_expect_return_did_not_return():
    helper = SuspendResumeHelper[str, str, str](coro(), loop="new")

    with pytest.raises(InvalidStateError, match="did not return"):
        helper.step_expect_return()

    assert helper.done()
    assert helper.cancelled()
    assert not helper.suspended()


def test_step_expect_suspend_did_not_suspend():
    helper = SuspendResumeHelper[str, str, str](coro(), loop="new")

    helper.step_expect_suspend()

    with pytest.raises(InvalidStateError, match="did not suspend"):
        helper.step_expect_suspend("resume value")

    assert helper.done()
    assert not helper.suspended()


def test_cancel_before_start():
    helper = SuspendResumeHelper[str, str, str](coro(), loop="new")

    helper.cancel()

    assert helper.done()
    assert helper.cancelled()
    assert not helper.started()
    assert not helper.complete()
    assert not helper.suspended()

    with pytest.raises(InvalidStateError, match="already done"):
        helper.step()


def test_cancel_after_start():
    helper = SuspendResumeHelper[str, str, str](coro(), loop="new")

    helper.step()

    assert helper.started()
    assert helper.suspended()

    helper.cancel()

    assert helper.done()
    assert helper.cancelled()
    assert not helper.complete()
    assert not helper.suspended()

    with pytest.raises(InvalidStateError, match="already done"):
        helper.step()


def test_cancel_after_resume():
    helper = SuspendResumeHelper[str, str, str](coro(), loop="new")

    helper.step()
    assert helper.started()
    assert helper.suspended()

    helper.step("resume value")
    helper.cancel()

    # Coro returns after being resumed, so cancel does not affect the result.
    assert helper.done()
    assert not helper.cancelled()
    assert helper.complete()
    assert not helper.suspended()

    with pytest.raises(InvalidStateError, match="already done"):
        helper.step()


def test_error_before_suspend():
    async def error_coro() -> str:
        msg = "before suspend"
        raise ValueError(msg)

    helper = SuspendResumeHelper[str, str, str](error_coro(), loop="new")

    with pytest.raises(ValueError, match="before suspend"):
        helper.step()

    assert helper.done()
    assert not helper.cancelled()
    assert not helper.complete()
    assert not helper.suspended()

    with pytest.raises(InvalidStateError, match="already done"):
        helper.step()


def test_error_after_suspend():
    async def error_coro() -> str:
        value = await suspend("suspended value")
        msg = f"after suspend with: {value}"
        raise ValueError(msg)

    helper = SuspendResumeHelper[str, str, str](error_coro(), loop="new")

    helper.step()

    assert helper.started()
    assert helper.suspended()

    with pytest.raises(ValueError, match="after suspend with: resume value"):
        helper.step("resume value")

    with pytest.raises(ValueError, match="after suspend with: resume value"):
        helper.result()

    assert helper.done()
    assert not helper.cancelled()
    assert not helper.complete()
    assert not helper.suspended()

    with pytest.raises(InvalidStateError, match="already done"):
        helper.step()


def test_abandon_never_started():
    def inner():
        helper = SuspendResumeHelper[str, str, str](coro(), loop="new")
        del helper

    with warnings.catch_warnings(action="error"):
        inner()
        gc.collect()


def test_abandon_after_start():
    def inner():
        helper = SuspendResumeHelper[str, str, str](coro(), loop="new")
        helper.step()
        assert helper.suspended()
        assert helper.started()
        del helper

    with warnings.catch_warnings(action="error"):
        inner()
        gc.collect()
