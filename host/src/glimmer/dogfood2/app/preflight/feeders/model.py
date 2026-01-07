# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.events import Emitter
from glimmer.common.geometry import Vec3
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood2.app.job import Feeder
from glimmer.dogfood2.app.preflight.common.check_model import BaseCheckModel


class State(StateEnum):
    INITIAL = enum.auto()
    """Step hasn't started and hasn't populated any useful information yet"""

    PREPARING = enum.auto()
    """Checking for feeder presence and populating initial state of feeders"""

    CHECKING_FEEDERS = enum.auto()
    """Checking each individual feeder"""

    READY = enum.auto()
    """All feeders have been checked and are ready for operator confirmation"""

    DONE = enum.auto()


@dataclass(kw_only=True)
class Check(BaseCheckModel):
    feeders: Sequence[FeederCheck] = field(init=False, default_factory=list)
    state: State = field(init=False, default=State.INITIAL)
    is_optional: bool = field(init=False, default=False)

    on_feeder_complete: Final[Emitter[FeederCheck]] = field(init=False, repr=False, default_factory=Emitter)

    @property
    def is_ready_for_flight(self) -> bool:
        return all(feeder.is_ready_for_flight for feeder in self.feeders)

    @property
    def is_all_feeders_done(self) -> bool:
        return all(feeders.is_done for feeders in self.feeders)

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

    # TODO: Should we have a separate state for this?
    def initialize(self, feeders: Iterable[Feeder]):
        self.feeders = [FeederCheck(feeder=feeder_) for feeder_ in feeders]

        for feeder in self.feeders:
            feeder.on_done.add_listener(self.handle_feeder_done)

        if self.is_ready_for_flight:
            self.state = State.READY

    def start_preparing(self):
        for feeder in self.feeders:
            feeder.feeder.is_initialized = False

        self.state = State.PREPARING
        self.notify_started()

    def finish_preparing(self, present_feeders: Sequence[str]):
        present_feeders_set = set(present_feeders)
        for feeder in self.feeders:
            if feeder.name in present_feeders_set:
                feeder.finish_checking_presence(is_present=True)

        self.is_optional = all(feeder.is_optional for feeder in self.feeders)

        if self.is_optional:
            self.finish_checking_feeders()
        else:
            self.start_checking_feeders()

    def start_checking_feeders(self):
        self.state = State.CHECKING_FEEDERS
        # once checking starts, finishing this is no longer optional.
        self.is_optional = False

    def handle_feeder_done(self, feeder: FeederCheck):
        if feeder.was_cancelled:
            self.cancel()
            return

        if feeder.was_completed:
            self.on_feeder_complete.fire(feeder)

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

        self.notify_completed()

    def skip(self):
        self.state = self.state.transition(
            State.READY,
            State.DONE,
            (self.is_optional, "must be optional"),
        )

        self.notify_skipped()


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
class FeederCheck(BaseCheckModel):
    feeder: Final[Feeder]
    state: FeederState = field(init=False, default=FeederState.INITIAL)

    def __post_init__(self):
        if self.is_optional:
            self.state = FeederState.READY
        elif self.feeder.is_initialized:
            self.finish_checking_presence(is_present=True)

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
        self.notify_started()

    def finish_checking_presence(self, *, is_present: bool):
        if is_present:
            self.feeder.is_initialized = True
            self.state = FeederState.PRESENT
        else:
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
        self.notify_completed()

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
        self.notify_skipped()
