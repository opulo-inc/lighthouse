# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.events import Emitter
from glimmer.common.geometry import Vec3
from glimmer.dogfood.app import feeders, job, settings
from glimmer.dogfood.common.wizard import StepOutcome

from .machine import IMachine
from .model import Flow, State, View, ViewableItem

# TODO: Eventually this should be provided via settings.
PLACEMENT_Z_CLEARANCE = 1.0


@dataclass(kw_only=True, slots=True)
class Service:
    job: Final[job.Service]
    feeders: Final[feeders.Service]
    machine: Final[IMachine]
    settings: Final[settings.Service]

    on_changed: Final[Emitter[Flow]] = field(default_factory=Emitter)
    on_done: Final[Emitter[Flow]] = field(default_factory=Emitter)
    _flow: Flow = field(init=False, repr=False, default_factory=Flow)

    def get(self) -> Flow:
        return self._flow

    @contextmanager
    def _mut(self):
        yield self._flow
        self.notify()

    def notify(self):
        self.on_changed.emit(self._flow)

    def reset(self):
        self._flow = Flow()
        self.on_changed.emit(self._flow)

    def start(self) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(State.INITIAL, State.READY)
            return flow

    def stop_viewing(self) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition((State.READY, State.VIEWING_ITEM), State.READY)
            flow.item = None
            flow.view = None
            flow.position = None
            self.notify()

            self.machine.move_to_park()

            return flow

    def view_item(self, item: ViewableItem, view: View) -> Flow:
        settings = self.settings.simplified()
        job = self.job.get()

        with self._mut() as flow:
            match item:
                case "visual_home":
                    position = Vec3(settings.nominal_homing_fiducial_position, settings.workplane_z)
                case "bottom_camera":
                    position = Vec3(settings.bottom_camera_position, settings.bottom_camera_focal_z)
                case ("feeder", feeder_name):
                    feeder = self.feeders.get(feeder_name)
                    position = feeder.position
                case ("fiducial", board_name, fiducial_name):
                    fiducial = job.boards[board_name].fiducials[fiducial_name]
                    xy = fiducial.confirmed_position or fiducial.pose.world_position
                    z = settings.workplane_z
                    position = Vec3(xy, z)
                case ("placement", board_name, placement_name):
                    placement = job.boards[board_name].placements[placement_name]
                    xy = placement.pose.world_position
                    z = settings.workplane_z + PLACEMENT_Z_CLEARANCE
                    position = Vec3(xy, z)

            if position is None:
                self.stop_viewing()
                return flow

            flow.state = flow.state.transition(
                (State.READY, State.VIEWING_ITEM),
                State.VIEWING_ITEM,
            )
            flow.item = item
            flow.view = view
            flow.position = position

            self.notify()

            match view:
                case "head":
                    self.machine.move_head(
                        position.xy,
                    )
                case "left" | "right":
                    self.machine.move_nozzle(
                        view,
                        position,
                    )

            return flow

    def confirm(self) -> Flow:
        with self._mut() as flow:
            if flow.state == State.VIEWING_ITEM:
                self.stop_viewing()

            flow.state = flow.state.transition(State.READY, State.DONE)
            flow.outcome = StepOutcome.COMPLETED

        self.on_done.emit(flow)

        return flow
