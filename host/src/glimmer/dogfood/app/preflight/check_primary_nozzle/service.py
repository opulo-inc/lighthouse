# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.geometry import Vec3

from .machine_service import IMachineService
from .model import CheckPrimaryNozzle


@dataclass(kw_only=True, slots=True)
class CheckPrimaryNozzleService(ChangeNotifier):
    machine: Final[IMachineService]
    check: Final[CheckPrimaryNozzle] = field(default_factory=CheckPrimaryNozzle)

    def __post_init__(self):
        self.check.add_listener(self.notify_listeners)

    @notify_listeners
    def prepare(self):
        machine = self.machine

        name = machine.get_primary_nozzle_name()
        reference = machine.get_primary_nozzle_reference_position()
        offset = machine.get_primary_nozzle_offset()

        self.check.prepare(
            name=name,
            reference_position=reference,
            initial_offset=offset,
        )

    @notify_listeners
    def move_to_reference(self):
        position = self.check.start_moving_to_reference()
        self.notify_listeners()

        self.machine.clear_primary_nozzle_rotation()
        self.machine.move_primary_nozzle_uncalibrated(position)

        self.check.finish_moving_to_reference()

    @notify_listeners
    def adjust_position(self, position: Vec3):
        self.check.adjust_position(position)
        self.machine.move_primary_nozzle_uncalibrated(position)

    @notify_listeners
    def confirm(self):
        self.check.confirm()
        self.machine.confirm_primary_nozzle_offset(self.check.offset)

    def skip(self):
        self.check.skip()

    def cancel(self):
        self.check.cancel()
