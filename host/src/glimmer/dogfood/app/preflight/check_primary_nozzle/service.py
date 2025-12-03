# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.events import Emitter
from glimmer.common.geometry import Vec3
from glimmer.dogfood.app.common.jogger import JoggerXYZ

from .machine_service import IMachineService
from .model import CheckPrimaryNozzle


@dataclass(kw_only=True, slots=True)
class CheckPrimaryNozzleService(ChangeNotifier):
    machine: IMachineService
    check: CheckPrimaryNozzle = field(default_factory=CheckPrimaryNozzle)

    on_complete: Final[Emitter[CheckPrimaryNozzle]] = field(init=False, repr=False, default_factory=Emitter)

    def __post_init__(self):
        name = self.machine.get_primary_nozzle_name()
        self.jogger = JoggerXYZ(
            name=f"{name}:xyz",
            robot=self.machine.create_primary_nozzle_robot(),
        )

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
        xyz = self.check.start_moving_to_reference()
        self.notify_listeners()

        self.machine.clear_primary_nozzle_rotation()
        self.jogger.move(xyz)

        self.check.finish_moving_to_reference()

    @notify_listeners
    def adjust_position(self, position: Vec3):
        self.jogger.move(position)
        self.check.adjust_position(position)

    @notify_listeners
    def confirm(self):
        self.check.confirm()
        self.machine.set_primary_nozzle_offset(self.check.offset)
        self.on_complete.fire(self.check)

    @notify_listeners
    def skip(self):
        self.check.skip()
        self.on_complete.fire(self.check)
