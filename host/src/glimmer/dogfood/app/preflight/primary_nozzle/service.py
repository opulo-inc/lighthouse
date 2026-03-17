# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.dogfood.app.calibration import Calibration
from glimmer.dogfood.common.datastore import IDatastore

from .machine import IMachine
from .model import Check


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[IDatastore]
    machine: Final[IMachine]
    on_done: Final[Callable[[], None]] | None = None

    def get(self) -> Check:
        with self.store.reader() as s:
            return s.get(Check)

    def start(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)
            calibration = s.get(Calibration)

            machine = self.machine

            name = machine.get_primary_nozzle_name()
            reference = calibration.primary_nozzle_reference_position
            offset = calibration.primary_nozzle_offset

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

            position = check.start_moving_to_reference()
            s.save(check)

            self.machine.clear_primary_nozzle_rotation()
            self.machine.move_primary_nozzle_uncalibrated(position)

            check.finish_moving_to_reference()
            s.save(check)

            return check

    def adjust_position(self, position: Vec3) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            check.adjust_position(position)
            s.save(check)

            self.machine.move_primary_nozzle_uncalibrated(position)

            return check

    def confirm(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)
            calibration = s.get(Calibration)

            check.confirm()
            s.save(check)

            calibration.primary_nozzle_offset = check.offset
            s.save(calibration)

            self.machine.confirm_primary_nozzle_offset(check.offset)

        if self.on_done:
            self.on_done()

        return check

    def skip(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)
            check.skip()
            s.save(check)

        if self.on_done:
            self.on_done()

        return check
