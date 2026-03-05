# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import ClassVar, Final

from glimmer.common.geometry import Vec3
from glimmer.common.result import Err, Ok
from glimmer.common.statemachine import InvalidStateError, StateEnum
from glimmer.dogfood.app.feeders import InitializeResult
from glimmer.dogfood.app.job import Feeder
from glimmer.dogfood.app.preflight import check


class State(StateEnum):
    INITIAL = enum.auto()
    """Step hasn't started and hasn't populated any useful information yet"""

    CHECKING_PRESENCE = enum.auto()
    """Checking for feeder presence and populating initial state of feeders"""

    CHECKING_FEEDERS = enum.auto()
    """Checking each individual feeder"""

    READY = enum.auto()
    """All feeders have been checked and are ready for operator confirmation"""

    DONE = enum.auto()


@dataclass(kw_only=True)
class Check(check.Check):
    NAME: ClassVar[str] = "feeders"

    feeders: Sequence[FeederCheck]

    state: State = field(init=False, default=State.INITIAL)
    is_optional: bool = field(init=False, default=False)

    def __post_init__(self):
        for feeder in self.feeders:
            feeder._on_done = self._handle_feeder_done  # pyright: ignore[reportPrivateUsage]

        if self.is_ready_for_flight:
            self.state = State.READY

    @classmethod
    def create(cls, feeders: Iterable[Feeder]):
        return cls(feeders=[FeederCheck(feeder=feeder_) for feeder_ in feeders])

    @property
    def is_ready_for_flight(self) -> bool:
        return all(feeder.is_ready_for_flight for feeder in self.feeders)

    @property
    def is_all_feeders_done(self) -> bool:
        return all(feeder.is_done for feeder in self.feeders)

    @property
    def is_checking(self) -> bool:
        return self.state == State.CHECKING_FEEDERS

    @property
    def current_feeder(self) -> FeederCheck | None:
        if not self.is_checking:
            return None

        for feeder in self.feeders:
            if not feeder.is_done:
                return feeder

        return None

    @property
    def expect_current_feeder(self) -> FeederCheck:
        if (feeder := self.current_feeder) is None:
            msg = "expected a current feeder"
            raise InvalidStateError(msg)
        return feeder

    def start_checking_presence(self):
        for feeder in self.feeders:
            feeder.feeder.is_initialized = False

        self.state = State.CHECKING_PRESENCE

    def finish_checking_presence(self, results: Mapping[str, InitializeResult]):
        feeders_by_name = {feeder.feeder.name: feeder for feeder in self.feeders}

        for feeder_name, result in results.items():
            feeder = feeders_by_name.get(feeder_name)
            if not feeder:
                continue
            feeder.finish_checking_presence(result)

        self.is_optional = all(feeder.is_optional for feeder in self.feeders)

        if self.is_optional:
            self.finish_checking_feeders()
        else:
            self.start_checking_feeders()

    def start_checking_feeders(self):
        self.state = State.CHECKING_FEEDERS
        # once checking starts, finishing this is no longer optional.
        self.is_optional = False

    def _handle_feeder_done(self, feeder: FeederCheck):
        if self.state == State.CHECKING_FEEDERS and self.is_all_feeders_done:
            self.finish_checking_feeders()

    def finish_checking_feeders(self):
        self.state = self.state.transition(
            ...,
            State.READY,
            (self.is_ready_for_flight, "feeders must be ready for flight"),
        )

    def confirm(self):
        self.state = self.state.transition(
            State.READY,
            State.DONE,
        )
        self.outcome = check.Outcome.COMPLETED

    def skip(self):
        self.state = self.state.transition(
            State.READY,
            State.DONE,
            (self.is_optional, "must be optional"),
        )
        self.outcome = check.Outcome.SKIPPED


class FeederState(StateEnum):
    INITIAL = enum.auto()
    """Initial state, not started, so presence not yet checked"""

    CHECKING_PRESENCE = enum.auto()
    """Checking that the feeder is present"""

    NOT_PRESENT = enum.auto()
    """Checked presence but not present"""

    PRESENT = enum.auto()
    """Present but not yet starting moving to pick position"""

    MOVING_TO_PICK_POSITION = enum.auto()
    """Moving to the pick location"""

    CHECKING_PICK_POSITION = enum.auto()
    """Waiting for the operator to confirm pick position"""

    READY = enum.auto()
    """Ready - typically set when the feeder has already been checked in a previous preflight run"""

    DONE = enum.auto()
    """Confirmed or skipped, if optional"""


@dataclass(kw_only=True)
class FeederCheck(check.Check):
    NAME: ClassVar[str] = "feeder"

    feeder: Final[Feeder]
    state: FeederState = field(init=False, default=FeederState.INITIAL)
    _on_done: Callable[[FeederCheck], None] | None = field(default=None, init=False, repr=False)

    def __post_init__(self):
        if self.is_optional:
            self.state = FeederState.READY
        elif self.feeder.is_initialized:
            self.finish_checking_presence(Ok(None))

    @property
    def name(self) -> str:
        return self.feeder.name

    @property
    def is_optional(self) -> bool:
        return self.is_ready_for_flight

    @property
    def is_ready_for_flight(self) -> bool:
        return self.feeder.is_ready_for_flight

    @property
    def is_present(self) -> bool:
        return self.feeder.is_initialized

    @property
    def is_confirmed(self) -> bool:
        return self.feeder.is_confirmed

    def start_checking_presence(self):
        self.feeder.is_initialized = False
        self.feeder.is_confirmed = False
        self.state = FeederState.CHECKING_PRESENCE

    def finish_checking_presence(self, result: InitializeResult):
        match result:
            case Ok():
                self.feeder.is_initialized = True
                self.state = FeederState.PRESENT
            case Err():
                self.feeder.is_initialized = False
                self.feeder.is_confirmed = False
                self.state = FeederState.NOT_PRESENT

    def start_moving_to_pick_position(self) -> tuple[str, Vec3]:
        assert self.feeder.pick_position is not None
        self.state = FeederState.MOVING_TO_PICK_POSITION
        self.feeder.is_confirmed = False
        return self.feeder.nozzle, self.feeder.pick_position

    def finish_moving_to_pick_position(self):
        self.state = FeederState.CHECKING_PICK_POSITION
        self.feeder.is_confirmed = False

    def set_default_pick_position(self, position: Vec3) -> Vec3:
        if self.feeder.pick_position is None:
            self.feeder.pick_position = position
            self.feeder.is_confirmed = False
        return self.feeder.pick_position

    def adjust_pick_position(self, position: Vec3) -> tuple[str, Vec3]:
        self.state.assert_in(FeederState.CHECKING_PICK_POSITION)
        self.feeder.pick_position = position
        return self.feeder.nozzle, self.feeder.pick_position

    def confirm(self):
        self.state = self.state.transition(
            ...,
            FeederState.DONE,
            (
                self.feeder.is_confirmable,
                "feeder must be confirmable",
            ),
        )
        self.feeder.is_confirmed = True

        self.outcome = check.Outcome.COMPLETED
        self._notify_done()

    def skip(self):
        self.state = self.state.transition(
            ...,
            FeederState.DONE,
            (
                (
                    self.is_optional,
                    "must be optional",
                ),
                (
                    self.feeder.is_confirmable,
                    "feeder must be confirmable",
                ),
            ),
        )

        self.feeder.is_confirmed = True

        self.outcome = check.Outcome.SKIPPED
        self._notify_done()

    def _notify_done(self):
        if self._on_done:
            self._on_done(self)
