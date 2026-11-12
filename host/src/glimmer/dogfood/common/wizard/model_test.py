# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum

import pytest

from glimmer.common.statemachine import InvalidStateError

from .model import Outcome, State, Step, StepOutcome, StepState, Wizard


class Name(enum.StrEnum):
    A = "a"
    B = "b"
    C = "c"


@pytest.fixture
def wizard() -> Wizard[Name]:
    return Wizard(name="test", steps=[Step(name=Name.A), Step(name=Name.B), Step(name=Name.C)])


def test_initial_state(wizard: Wizard[Name]):
    assert wizard.state == State.INITIAL
    assert wizard.outcome == Outcome.NOT_DONE
    assert not wizard.is_done
    assert not wizard.is_completed
    assert not wizard.is_cancelled
    assert wizard.current_step is None
    assert all(s.state == StepState.INITIAL for s in wizard.steps)


def test_start_returns_first_step_and_activates_it(wizard: Wizard[Name]):
    assert wizard.start() == Name.A
    assert wizard.state == State.IN_PROGRESS
    assert wizard.steps[0].state == StepState.IN_PROGRESS
    assert wizard.steps[1].state == StepState.INITIAL
    assert wizard.current_step is wizard.steps[0]


@pytest.fixture
def started(wizard: Wizard[Name]) -> Wizard[Name]:
    wizard.start()
    return wizard


def test_start_twice_raises(started: Wizard[Name]):
    with pytest.raises(InvalidStateError):
        started.start()


def test_finish_step_advances_to_next(started: Wizard[Name]):
    assert started.finish_current_step(Name.A, StepOutcome.COMPLETED) is False

    assert started.steps[0].state == StepState.DONE
    assert started.steps[0].outcome == StepOutcome.COMPLETED
    assert started.steps[1].state == StepState.IN_PROGRESS
    assert started.steps[2].state == StepState.INITIAL
    assert started.current_step is started.steps[1]
    assert started.state == State.IN_PROGRESS


def test_finish_step_records_skipped(started: Wizard[Name]):
    started.finish_current_step(Name.A, StepOutcome.SKIPPED)

    assert started.steps[0].outcome == StepOutcome.SKIPPED
    assert started.steps[0].is_done
    assert started.current_step is started.steps[1]


def test_finish_last_step_completes_wizard(started: Wizard[Name]):
    assert started.finish_current_step(Name.A, StepOutcome.COMPLETED) is False
    assert started.finish_current_step(Name.B, StepOutcome.SKIPPED) is False
    assert started.finish_current_step(Name.C, StepOutcome.COMPLETED) is True

    assert started.is_done
    assert started.is_completed
    assert not started.is_cancelled
    assert started.is_all_steps_done
    assert started.current_step is None


def test_single_step_wizard_completes_immediately():
    wizard = Wizard(name="test", steps=[Step(name=Name.A)])
    wizard.start()

    assert wizard.finish_current_step(Name.A, StepOutcome.COMPLETED) is True
    assert wizard.is_completed


def test_finish_wrong_step_raises(started: Wizard[Name]):
    with pytest.raises(InvalidStateError, match="expected current step"):
        started.finish_current_step(Name.B, StepOutcome.COMPLETED)

    assert started.steps[0].state == StepState.IN_PROGRESS
    assert started.steps[0].outcome == StepOutcome.NOT_DONE


def test_finish_with_not_done_outcome_raises(started: Wizard[Name]):
    with pytest.raises(InvalidStateError, match="not_done"):
        started.finish_current_step(Name.A, StepOutcome.NOT_DONE)

    assert started.steps[0].state == StepState.IN_PROGRESS


def test_finish_before_start_raises(wizard: Wizard[Name]):
    with pytest.raises(InvalidStateError, match="no current step"):
        wizard.finish_current_step(Name.A, StepOutcome.COMPLETED)


def test_finish_after_completion_raises(started: Wizard[Name]):
    for name in Name:
        started.finish_current_step(name, StepOutcome.COMPLETED)

    with pytest.raises(InvalidStateError, match="no current step"):
        started.finish_current_step(Name.C, StepOutcome.COMPLETED)


def test_cancel(started: Wizard[Name]):
    started.finish_current_step(Name.A, StepOutcome.COMPLETED)
    started.cancel()

    assert started.is_done
    assert started.is_cancelled
    assert not started.is_completed
    assert started.current_step is None


def test_cancel_before_start_raises(wizard: Wizard[Name]):
    with pytest.raises(InvalidStateError):
        wizard.cancel()


def test_finish_after_cancel_raises(started: Wizard[Name]):
    started.cancel()

    with pytest.raises(InvalidStateError):
        started.finish_current_step(Name.A, StepOutcome.COMPLETED)


def test_reset_allows_restart(started: Wizard[Name]):
    started.finish_current_step(Name.A, StepOutcome.COMPLETED)
    started.reset()

    assert started.state == State.INITIAL
    assert started.outcome == Outcome.NOT_DONE
    assert all(s.state == StepState.INITIAL for s in started.steps)
    assert all(s.outcome == StepOutcome.NOT_DONE for s in started.steps)
    assert started.start() == Name.A
