# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Emitter, Listen
from glimmer.common.geometry import Vec3
from glimmer.dogfood.app import settings as settingspkg
from glimmer.dogfood.common import store

from .machine import IMachine
from .model import Check

type IStore = store.singleton.IStore[Check]


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[Check]]

    def get(self) -> Check: ...


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[IStore]
    machine: Final[IMachine]
    settings: Final[settingspkg.Service]

    on_changed: Final[Emitter[Check]] = field(default_factory=Emitter)
    on_done: Final[Emitter[Check]] = field(default_factory=Emitter)

    def get(self) -> Check:
        return self.store.get()

    @contextmanager
    def _mut(self) -> Generator[tuple[Check, Callable[[], None]]]:
        check = self.get()

        def notify():
            self.store.save(check)
            self.on_changed.emit(check)

        yield check, notify

        notify()

    def start(self) -> Check:
        machine = self.machine

        with self._mut() as (check, _):
            settings = self.settings.simplified()

            name = machine.get_primary_nozzle_name()
            reference = Vec3(
                settings.nominal_homing_fiducial_position,
                settings.workplane_z,
            )
            offset = Vec3(settings.left_nozzle_offset, 0)

            check.start(
                name=name,
                reference_position=reference,
                initial_offset=offset,
            )

            return check

    def move_to_reference(self) -> Check:
        with self._mut() as (check, notify):
            position = check.start_moving_to_reference()
            notify()

            self.machine.clear_primary_nozzle_rotation()
            self.machine.move_primary_nozzle_uncalibrated(position)

            check.finish_moving_to_reference()
            return check

    def adjust_position(self, position: Vec3) -> Check:
        with self._mut() as (check, notify):
            check.adjust_position(position)
            notify()

            self.machine.move_primary_nozzle_uncalibrated(position)

            return check

    def confirm(self) -> Check:
        with self._mut() as (check, _):
            settings = self.settings.simplified()
            settings.left_nozzle_offset = check.offset.xy
            self.settings.save(settings)

            self.machine.confirm_primary_nozzle_offset(check.offset)

            check.confirm()

        self.on_done.emit(check)

        return check

    def skip(self) -> Check:
        with self._mut() as (check, _):
            check.skip()

        self.on_done.emit(check)

        return check
