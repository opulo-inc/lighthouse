# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.dogfood.app.preflight import check

from .machine import IMachine
from .model import CalibrationInfo, Check, ViewableItemAndView, ViewableItemKey

type Store = check.IStore[Check]
type Session = check.ISession[Check]


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[Store]
    machine: Final[IMachine]
    on_done: Final[Callable[[], None]] | None = None

    @property
    def calibration_info(self) -> CalibrationInfo:
        # TODO: Maybe move this into IMachine?
        return CalibrationInfo(
            visual_home_position=self.machine.get_visual_home_position(),
            bottom_camera_position=self.machine.get_bottom_camera_position(),
            bottom_camera_pixels_per_mm=self.machine.get_bottom_camera_pixels_per_mm(),
            primary_nozzle_offset=self.machine.get_primary_nozzle_offset(),
            secondary_nozzle_offset=self.machine.get_secondary_nozzle_offset(),
            workplane_z=self.machine.get_workplane_z(),
        )

    def get(self) -> Check:
        return self.store.check()

    def start(self) -> Check:
        with self.store.session() as session:
            check = session.check
            check.start(calibration_info=self.calibration_info)
            session.save_check()
            return check

    def move_to_park(self) -> Check:
        with self.store.session() as session:
            return self._move_to_park_locked(session)

    def _move_to_park_locked(self, session: Session) -> Check:
        check = session.check

        check.stop_viewing()
        session.save_check()

        self.machine.move_to_park()

        return check

    def view_item(self, key: ViewableItemAndView | ViewableItemKey) -> Check:
        with self.store.session() as session:
            check = session.check

            item, view, position = check.start_viewing(key)
            session.save_check()

            if position is None:
                self._move_to_park_locked(session)
                return check

            default_nozzle = check.item_default_nozzle(item)

            match view:
                case "head":
                    self.machine.move_head(position.xy)
                case "left" | "right":
                    self.machine.move_nozzle(view, position)
                case "nozzle":
                    self.machine.move_nozzle(default_nozzle, position)

            return check

    def confirm(self) -> Check:
        with self.store.session() as session:
            check = session.check

            if check.is_viewing:
                self._move_to_park_locked(session)

            check.confirm()
            session.save_check()

        if self.on_done:
            self.on_done()

        return check
