# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.events import Emitter
from glimmer.common.geometry import Vec2, Vec3
from glimmer.common.result import unwrap
from glimmer.common.statemachine import InvalidStateError
from glimmer.dogfood.app import settings
from glimmer.dogfood.app.feeders import strip

from .machine import IMachine
from .model import Flow, State, StepOutcome


@dataclass(kw_only=True, slots=True)
class Service:
    machine: Final[IMachine]
    strip: Final[strip.Service]
    settings: Final[settings.Service]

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
        feeder = self.strip.get(feeder_name=self.expect().feeder_name)
        assert feeder is not None
        return feeder

    def set_feeder(self, feeder_name: str | None):
        self._feeder_name = feeder_name
        self.reset()

    def feeder_position(self) -> Vec3:
        feeder = self.feeder()
        position = feeder.position
        assert position is not None
        return position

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
            feeder = self.feeder()
            flow.state = flow.state.transition(
                (State.INITIAL, State.SET_XYZ, State.SET_CONFIG, State.REVIEW),
                State.STARTED,
            )

            if feeder.position is None:
                self.strip.set_config(
                    feeder.name,
                    strip.ConfigUpdates(
                        position=self.machine.get_nozzle_position(feeder.nozzle),
                    ),
                )

            return flow

    def move_to_initial(self):
        with self._mut() as flow:
            flow.state = flow.state.transition(State.STARTED, State.SET_XY)

            position = self.feeder_position()
            self.machine.move_camera(position.xy)

            return flow

    def move_xy(self, position: Vec2):
        with self._mut() as flow:
            feeder = self.feeder()

            flow.state.assert_in(State.SET_XY)
            self.notify()

            xyz = Vec3(position, self.feeder_position().z)

            self.strip.set_config(
                feeder.name,
                strip.ConfigUpdates(position=xyz),
            )

            self.machine.move_camera(xyz.xy)

            return flow

    def confirm_xy(self):
        with self._mut() as flow:
            feeder = self.feeder()
            position = feeder.position

            flow.state = flow.state.transition(
                State.SET_XY,
                State.SET_XYZ,
                ((position is not None, "must have a valid position")),
            )
            assert position is not None

            self.machine.move_nozzle(
                feeder.nozzle,
                position,
            )

            return flow

    def move_xyz(self, position: Vec3):
        with self._mut() as flow:
            feeder = self.feeder()

            flow.state.assert_in(State.SET_XYZ)
            self.notify()

            self.strip.set_config(
                feeder.name,
                strip.ConfigUpdates(position=position),
            )

            self.machine.move_nozzle(feeder.nozzle, position)

            return flow

    def confirm_xyz(self):
        with self._mut() as flow:
            feeder = self.feeder()
            position = feeder.position

            flow.state = flow.state.transition(
                State.SET_XYZ,
                State.SET_CONFIG,
                ((position is not None, "must have a valid position")),
            )

            self.machine.move_nozzle_to_safe_z(feeder.nozzle)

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

            return flow

    def confirm(self) -> Flow:
        with self._mut() as flow:
            feeder = self.feeder()

            # TODO: Does this need to be wrapped in an err?
            unwrap(self.strip.confirm(feeder.name))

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
