# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec2
from glimmer.dogfood.app.managed_images.store import SupportsSaveImage
from glimmer.dogfood.app.preflight import measurement
from glimmer.dogfood.common.datastore import IDatastore

from .machine import IMachine
from .model import Check, State


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[IDatastore]
    images: Final[SupportsSaveImage]
    machine: Final[IMachine]

    def get(self) -> Check:
        with self.store.reader() as s:
            return s.get(Check)

    def start(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)
            check.start()
            s.save(check)
            return check

    def move_to_initial(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            if check.state == State.INITIAL:
                check.start()
                s.save(check)

            start_position = check.start_moving_to_initial()
            s.save(check)

            self.machine.move_head(start_position)

            check.finish_moving_to_initial()
            s.save(check)

            return check

    def measure(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            if check.state == State.INITIAL:
                check.start()
                s.save(check)

            if check.state == State.STARTED:
                check = self.move_to_initial()
                s.save(check)

            position = check.start_measuring()
            s.save(check)

            result = self.machine.measure_fiducial_position(
                starting_position=position,
                options=check.options,
            )

            result = measurement.save_result_image(
                self.images,
                result,
            )

            _, position = check.finish_measuring(result)
            s.save(check)

            # move back to starting position if needed
            self.machine.move_head(position)

            return check

    def adjust_position(self, position: Vec2) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            position = check.adjust_position(position)
            s.save(check)

            self.machine.move_head(position)

        return check

    def adjust_options(self, options: measurement.FiducialOptions) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)
            check.adjust_options(options=options)
            s.save(check)

        return check

    def confirm_measured(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)
            check.confirm_measured()
            s.save(check)

        return check

    def confirm_manual(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)
            check.confirm_manual()
            s.save(check)

        return check

    def skip(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)
            check.skip()
            s.save(check)

        return check
