# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Sequence
from dataclasses import dataclass, field

from glimmer.common.statemachine import InvalidStateError, StateEnum


class State(StateEnum):
    INITIAL = enum.auto()
    IN_PROGRESS = enum.auto()
    DONE = enum.auto()


class Outcome(StateEnum):
    NOT_DONE = enum.auto()
    COMPLETED = enum.auto()
    CANCELLED = enum.auto()


class StepState(StateEnum):
    INITIAL = enum.auto()
    IN_PROGRESS = enum.auto()
    DONE = enum.auto()


class StepOutcome(StateEnum):
    NOT_DONE = enum.auto()
    COMPLETED = enum.auto()
    SKIPPED = enum.auto()


@dataclass(kw_only=True, slots=True)
class Step[StepNameT: enum.StrEnum | str]:
    name: StepNameT
    state: StepState = field(init=False, default=StepState.INITIAL)
    outcome: StepOutcome = field(init=False, default=StepOutcome.NOT_DONE)

    @property
    def is_done(self) -> bool:
        return self.state == StepState.DONE


@dataclass(kw_only=True, slots=True, repr=False)
class Wizard[StepNameT: enum.StrEnum | str]:
    name: str
    steps: Sequence[Step[StepNameT]] = field(default_factory=list)
    state: State = field(init=False, default=State.INITIAL)
    outcome: Outcome = field(init=False, default=Outcome.NOT_DONE)

    @property
    def is_done(self) -> bool:
        return self.state == State.DONE

    @property
    def is_cancelled(self) -> bool:
        return self.outcome == Outcome.CANCELLED

    @property
    def is_completed(self) -> bool:
        return self.outcome == Outcome.COMPLETED

    @property
    def is_all_steps_done(self) -> bool:
        return all(step.is_done for step in self.steps)

    @property
    def current_step(self) -> Step | None:
        if self.is_done:
            return None

        for step in self.steps:
            if step.state == StepState.IN_PROGRESS:
                return step

        return None

    def reset(self):
        self.state = State.INITIAL
        self.outcome = Outcome.NOT_DONE
        for step in self.steps:
            step.state = StepState.INITIAL
            step.outcome = StepOutcome.NOT_DONE

    def start(self) -> StepNameT:
        self.state = self.state.transition(
            State.INITIAL,
            State.IN_PROGRESS,
        )
        first_step = self.steps[0]
        first_step.state = first_step.state.transition(StepState.INITIAL, StepState.IN_PROGRESS)
        return first_step.name

    def finish_current_step(self, step_name: StepNameT, outcome: StepOutcome) -> bool:
        if (current := self.current_step) is None:
            msg = "no current step"
            raise InvalidStateError(msg)

        if step_name != current.name:
            msg = f"expected current step to be {current.name} but got {step_name}"
            raise InvalidStateError(msg)

        if outcome == StepOutcome.NOT_DONE:
            msg = "cannot complete step with outcome 'not_done'"
            raise InvalidStateError(msg)

        current.state = StepState.DONE
        current.outcome = outcome

        if not self.is_done and self.is_all_steps_done:
            self.state = State.DONE
            self.outcome = Outcome.COMPLETED
            return True

        current_idx = self.steps.index(current)

        if current_idx + 1 < len(self.steps):
            next_step = self.steps[current_idx + 1]
            next_step.state = next_step.state.transition(StepState.INITIAL, StepState.IN_PROGRESS)
        else:
            next_step = None
            # TODO: Assert done?

        return False

    def cancel(self):
        self.state = self.state.transition(
            State.IN_PROGRESS,
            State.DONE,
        )
        self.outcome = self.outcome.transition(
            Outcome.NOT_DONE,
            Outcome.CANCELLED,
        )
