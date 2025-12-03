# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.events import Emitter
from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood.app.common.jogger import JoggerXYZ

from .machine_service import IMachineService
from .model import CheckSecondaryNozzle, State
from .values import MeasureNozzleOptions


@dataclass(kw_only=True, slots=True)
class CheckSecondaryNozzleService(ChangeNotifier):
    machine: IMachineService
    check: CheckSecondaryNozzle = field(default_factory=CheckSecondaryNozzle)

    on_complete: Final[Emitter[CheckSecondaryNozzle]] = field(init=False, repr=False, default_factory=Emitter)

    def __post_init__(self):
        name = self.machine.get_secondary_nozzle_name()
        self.jogger = JoggerXYZ(
            name=f"{name}:xy",
            robot=self.machine.create_secondary_nozzle_robot(),
        )

    @notify_listeners
    def prepare(self):
        machine = self.machine

        name = machine.get_secondary_nozzle_name()
        reference = machine.get_secondary_nozzle_reference_position()
        offset = machine.get_secondary_nozzle_offset()

        self.check.prepare(
            name=name,
            reference_position=reference,
            initial_offset=offset,
        )

    @notify_listeners
    def move_to_reference(self):
        reference_position = self.check.start_moving_to_reference()
        self.notify_listeners()

        self.machine.clear_secondary_nozzle_rotation()
        self.jogger.move(reference_position)

        self.check.finish_moving_to_reference()

    @notify_listeners
    def measure(self):
        check = self.check
        machine = self.machine
        jogger = self.jogger

        if check.state == State.PREPARED:
            self.move_to_reference()

        check.start_measuring()
        self.notify_listeners()

        with jogger.checkpoint() as commit:
            result = machine.measure_secondary_nozzle(
                starting_position=jogger.position.xy,
                options=check.options,
            )

            if check.finish_measuring(result):
                commit()

    @notify_listeners
    def adjust_position(self, position: Vec2):
        self.jogger.move(Vec3(position, self.jogger.position.z))
        self.check.adjust_position(position)

    @notify_listeners
    def adjust_options(self, options: MeasureNozzleOptions):
        self.check.adjust_options(options=options)

    @notify_listeners
    def confirm_measured(self):
        confirmed_position = self.check.confirm_measured()
        self._confirm(confirmed_position)

    @notify_listeners
    def confirm_manual(self):
        confirmed_position = self.check.confirm_manual()
        self._confirm(confirmed_position)

    def _confirm(self, position: Vec2):
        self.machine.set_secondary_nozzle_offset(position)
        self.on_complete.fire(self.check)

    @notify_listeners
    def skip(self):
        self.check.skip()
        self.on_complete.fire(self.check)
