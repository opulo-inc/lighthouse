# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.events import Emitter
from glimmer.common.geometry import Vec2
from glimmer.dogfood.app.job.models import Fiducial

from .machine_service import IMachineService
from .model import CheckFiducial, MeasureFiducialOptions, State


@dataclass(kw_only=True, slots=True)
class CheckFiducialService(ChangeNotifier):
    check: CheckFiducial
    machine: IMachineService

    on_complete: Final[Emitter[CheckFiducial]] = field(init=False, repr=False, default_factory=Emitter)

    @classmethod
    def create(cls, fiducial: Fiducial, *, machine: IMachineService):
        return cls(
            check=CheckFiducial(fiducial=fiducial),
            machine=machine,
        )

    @notify_listeners
    def prepare(self):
        self.check.prepare()

    @notify_listeners
    def move_to_start(self):
        start_position = self.check.start_moving_to_start()
        self.notify_listeners()

        self.machine.move_head(start_position)

        self.check.finish_moving_to_start()

    @notify_listeners
    def measure(self):
        check = self.check
        machine = self.machine

        if self.check.state == State.PREPARED:
            self.move_to_start()

        position = check.start_measuring()
        self.notify_listeners()

        result = machine.measure_fiducial(
            starting_position=position,
            options=check.options,
        )

        _, position = check.finish_measuring(result)

        # move back to starting position if needed
        self.machine.move_head(position)

    @notify_listeners
    def adjust_position(self, position: Vec2):
        position = self.check.adjust_position(position)
        self.machine.move_head(position)

    @notify_listeners
    def adjust_options(self, options: MeasureFiducialOptions):
        self.check.adjust_options(options=options)

    @notify_listeners
    def confirm_measured(self):
        self.check.confirm_measured()
        self.on_complete.fire(self.check)

    @notify_listeners
    def confirm_manual(self):
        self.check.confirm_manual()
        self.on_complete.fire(self.check)

    @notify_listeners
    def skip(self):
        self.check.skip()
        self.on_complete.fire(self.check)
