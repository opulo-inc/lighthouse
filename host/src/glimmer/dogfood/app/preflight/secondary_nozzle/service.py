# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood.app.calibration import Calibration
from glimmer.dogfood.app.managed_images import SupportsSaveImage
from glimmer.dogfood.app.preflight import measurement
from glimmer.dogfood.common.datastore import IDatastore

from .machine import IMachine
from .model import Check, State


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[IDatastore]
    images: Final[SupportsSaveImage]
    machine: Final[IMachine]
    on_done: Final[Callable[[], None]] | None = None

    def get(self) -> Check:
        with self.store.reader() as s:
            return s.get(Check)

    def start(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)
            cal = s.get(Calibration)

            machine = self.machine

            name = machine.get_secondary_nozzle_name()
            reference = cal.bottom_camera_position
            offset = cal.secondary_nozzle_offset

            check.start(
                name=name,
                reference_position=reference,
                initial_offset=offset,
            )
            s.save(check)

            return check

    def move_to_reference(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            reference_position = check.start_moving_to_reference()
            s.save(check)

            self.machine.clear_secondary_nozzle_rotation()
            self.machine.move_secondary_nozzle_uncalibrated(reference_position)

            check.finish_moving_to_reference()
            s.save(check)

            return check

    def measure(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            if check.state == State.STARTED:
                check = self.move_to_reference()

            position = check.start_measuring()
            s.save(check)

            result = self.machine.measure_secondary_nozzle_position(
                starting_position=position,
                options=check.options,
            )

            result = measurement.save_result_image(
                self.images,
                result,
            )

            _, position = check.finish_measuring(result)
            s.save(check)

            # move back to the starting position if needed
            self.machine.move_secondary_nozzle_uncalibrated(position)

        return check

    def adjust_position(self, position: Vec2 | Vec3) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            position = check.adjust_position(position)
            s.save(check)

            self.machine.move_secondary_nozzle_uncalibrated(position)

            return check

    def adjust_options(self, options: measurement.NozzleOptions) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            check.adjust_options(options=options)
            s.save(check)

            return check

    def confirm_measured(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            confirmed_offset = check.confirm_measured()
            s.save(check)

            self._save_offset(confirmed_offset)

        self._notify_done()
        return check

    def confirm_manual(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            confirmed_offset = check.confirm_manual()
            s.save(check)

            self._save_offset(confirmed_offset)

        self._notify_done()
        return check

    def _save_offset(self, confirmed_offset: Vec3):
        with self.store.writer() as s:
            cal = s.get(Calibration)
            cal.secondary_nozzle_offset = confirmed_offset
            s.save(cal)

        self.machine.confirm_secondary_nozzle_offset(confirmed_offset)

    def skip(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)
            check.skip()
            s.save(check)

        self._notify_done()
        return check

    def _notify_done(self):
        if self.on_done is not None:
            self.on_done()
