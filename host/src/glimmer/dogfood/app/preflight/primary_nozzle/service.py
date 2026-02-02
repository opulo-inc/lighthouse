# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.dogfood.app.preflight import check

from .machine import IMachine
from .model import Check

type Store = check.IStore[Check]
type Session = check.ISession[Check]


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[Store]
    machine: Final[IMachine]
    on_done: Final[Callable[[], None]] | None = None

    def get(self) -> Check:
        return self.store.check()

    def start(self) -> Check:
        with self.store.session() as session:
            check = session.check

            machine = self.machine

            name = machine.get_primary_nozzle_name()
            reference = machine.get_primary_nozzle_reference_position()
            offset = machine.get_primary_nozzle_offset()

            check.start(
                name=name,
                reference_position=reference,
                initial_offset=offset,
            )
            session.save_check()

            return check

    def move_to_reference(self) -> Check:
        with self.store.session() as session:
            check = session.check

            position = check.start_moving_to_reference()
            session.save_check()

            self.machine.clear_primary_nozzle_rotation()
            self.machine.move_primary_nozzle_uncalibrated(position)

            check.finish_moving_to_reference()
            session.save_check()

            return check

    def adjust_position(self, position: Vec3) -> Check:
        with self.store.session() as session:
            check = session.check

            check.adjust_position(position)
            session.save_check()

            self.machine.move_primary_nozzle_uncalibrated(position)

            return check

    def confirm(self) -> Check:
        with self.store.session() as session:
            check = session.check

            check.confirm()
            session.save_check()

            self.machine.confirm_primary_nozzle_offset(check.offset)

        if self.on_done:
            self.on_done()

        return check

    def skip(self) -> Check:
        with self.store.session() as session:
            check = session.check
            check.skip()
            session.save_check()

        if self.on_done:
            self.on_done()

        return check
