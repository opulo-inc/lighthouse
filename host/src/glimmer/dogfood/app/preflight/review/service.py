# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.dogfood.common.datastore import IDatastore

from .machine import IMachine
from .model import CalibrationInfo, Check, ViewableItemAndView, ViewableItemKey


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[IDatastore]
    machine: Final[IMachine]
    on_done: Final[Callable[[], None]] | None = None

    @property
    def calibration_info(self) -> CalibrationInfo:
        # TODO: Maybe move this into IMachine? eventually, probably, into PickAndPlace?
        return CalibrationInfo(
            visual_home_position=self.machine.get_visual_home_position(),
            bottom_camera_position=self.machine.get_bottom_camera_position(),
            bottom_camera_pixels_per_mm=self.machine.get_bottom_camera_pixels_per_mm(),
            primary_nozzle_offset=self.machine.get_primary_nozzle_offset(),
            secondary_nozzle_offset=self.machine.get_secondary_nozzle_offset(),
            workplane_z=self.machine.get_workplane_z(),
        )

    def get(self) -> Check:
        with self.store.reader() as s:
            return s.get(Check)

    def start(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)
            check.start(calibration_info=self.calibration_info)
            s.save(check)
            return check

    def move_to_park(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check).stop_viewing()
            s.save(check)

            self.machine.move_to_park()

            return s.get(Check)

    def view_item(self, key: ViewableItemAndView | ViewableItemKey) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            _, view, position = check.start_viewing(key)
            s.save(check)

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
        with self.store.writer() as s:
            check = s.get(Check)

            if check.is_viewing:
                self.move_to_park()

            check.confirm()
            s.save(check)

        if self.on_done:
            self.on_done()

        return check
