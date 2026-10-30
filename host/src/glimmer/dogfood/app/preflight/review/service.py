# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Emitter, Listen
from glimmer.common.geometry.vec3 import Vec3
from glimmer.dogfood.app import feeders, job, settings

from .machine import IMachine
from .model import Check, View, ViewableItem

# TODO: Eventually this should be provided via settings.
PLACEMENT_Z_CLEARANCE = 1.0


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[Check]]

    def get(self) -> Check: ...


@dataclass(kw_only=True, slots=True)
class Service:
    job: Final[job.Service]
    feeders: Final[feeders.Service]
    machine: Final[IMachine]
    settings: Final[settings.Service]

    on_changed: Final[Emitter[Check]] = field(default_factory=Emitter)
    on_done: Final[Emitter[Check]] = field(default_factory=Emitter)
    _check: Check = field(init=False, repr=False, default_factory=Check)

    def get(self) -> Check:
        return self._check

    @contextmanager
    def _mut(self):
        yield self._check
        self._notify()

    def _notify(self):
        self.on_changed.emit(self._check)

    def reset(self):
        self._check = Check()
        self.on_changed.emit(self._check)

    def start(self) -> Check:
        with self._mut() as check:
            check.start()
            return check

    def move_to_park(self) -> Check:
        with self._mut() as check:
            check.stop_viewing()
            self._notify()

            self.machine.move_to_park()

            return check

    def view_item(self, item: ViewableItem, view: View) -> Check:
        settings = self.settings.simplified()
        job = self.job.get()

        with self._mut() as check:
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

            check.start_viewing(item, view, position)
            self._notify()

            if position is None:
                self.move_to_park()
                return check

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

            return check

    def confirm(self) -> Check:
        with self._mut() as check:
            if check.is_viewing:
                self.move_to_park()

            check.confirm()

        self.on_done.emit(check)

        return check
