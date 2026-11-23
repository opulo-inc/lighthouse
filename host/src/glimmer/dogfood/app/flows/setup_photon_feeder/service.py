# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.events import Emitter
from glimmer.common.geometry import Vec3
from glimmer.common.result import unwrap
from glimmer.common.statemachine import InvalidStateError
from glimmer.dogfood.app.feeders import photon
from glimmer.dogfood.app.feeders.photon.service import ConfigUpdates

from .machine import IMachine
from .model import Flow, State, StepOutcome


@dataclass(kw_only=True, slots=True)
class Service:
    machine: Final[IMachine]
    photon: Final[photon.Service]

    on_done: Final[Emitter[Flow]] = field(default_factory=Emitter, init=False, repr=False)
    on_changed: Final[Emitter[Flow | None]] = field(default_factory=Emitter, init=False, repr=False)

    _feeder_name: str | None = field(default=None, init=False)
    _flow: Flow | None = field(default=None, init=False)

    def get(self) -> Flow | None:
        return self._flow

    def expect(self) -> Flow:
        if (flow := self._flow) is None:
            msg = "no feeder is being setup"
            raise InvalidStateError(msg)
        return flow

    def feeder(self):
        feeder = self.photon.get(feeder_name=self.expect().feeder_name)
        assert feeder is not None
        return feeder

    def set_feeder(self, feeder_name: str | None):
        self._feeder_name = feeder_name
        self.reset()

    @contextmanager
    def _mut(self) -> Generator[Flow]:
        yield self.expect()
        self.notify()

    def notify(self):
        self.on_changed.emit(self._flow)

    def reset(self):
        self._flow = Flow(feeder_name=self._feeder_name) if self._feeder_name else None
        self.notify()

    def start(self) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(
                (State.INITIAL, State.SET_CONFIG, State.REVIEW),
                State.SET_ADDRESS,
            )
            return flow

    def check_presence(self) -> Flow:
        with self._mut() as flow:
            flow.state.assert_in(State.SET_ADDRESS)

            feeder = self.feeder()
            if not feeder.is_address_valid:
                return flow

            self.photon.check_presence(feeder_name=flow.feeder_name)
            return flow

    def update_address(self, address: int) -> Flow:
        with self._mut() as flow:
            flow.state.assert_in(State.SET_ADDRESS)

            self.photon.set_config(
                flow.feeder_name,
                ConfigUpdates(address=address),
            )

            self.check_presence()

            return flow

    def confirm_address(self) -> Flow:
        with self._mut() as flow:
            feeder = self.feeder()

            if not feeder.is_present:
                self.check_presence()

            flow.state = flow.state.transition(
                State.SET_ADDRESS,
                State.SET_CONFIG,
                (
                    (feeder.is_address_valid, "must have a valid address"),
                    (feeder.is_present, "feeder must be present"),
                ),
            )
            if feeder.position is None:
                self.photon.set_config(
                    feeder.name,
                    photon.ConfigUpdates(
                        position=self.machine.get_nozzle_position(feeder.nozzle),
                    ),
                )

            return flow

    def move(self, position: Vec3):
        with self._mut() as flow:
            feeder = self.feeder()

            flow.state.assert_in(State.SET_CONFIG)
            self.notify()

            self.photon.set_config(
                feeder.name,
                photon.ConfigUpdates(
                    position=position,
                ),
            )

            self.machine.move_nozzle(feeder.nozzle, position)

            return flow

    def confirm_config(self) -> Flow:
        with self._mut() as flow:
            feeder = self.feeder()

            flow.state = flow.state.transition(
                State.SET_CONFIG,
                State.REVIEW,
                (
                    (feeder.position is not None, "must have a valid position"),
                    (feeder.resolved_part is not None, "must have a valid part"),
                    (feeder.is_configured is True, "feeder must be fully configured"),
                ),
            )

            self.machine.move_nozzle_to_safe_z(feeder.nozzle)

            return flow

    def confirm(self) -> Flow:
        with self._mut() as flow:
            feeder = self.feeder()

            # TODO: Does this need to be wrapped in an err?
            unwrap(self.photon.confirm(feeder.name))

            flow.state = flow.state.transition(
                State.REVIEW,
                State.DONE,
                (
                    (feeder.is_configured, "feeder must be configured"),
                    (feeder.is_confirmed, "feeder must have confirmed"),
                ),
            )
            flow.outcome = StepOutcome.COMPLETED

            self.on_done.emit(flow)

            return flow
