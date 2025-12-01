# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.events import Emitter
from glimmer.common.geometry import Vec2
from glimmer.dogfood.app.common.jogger import JoggerXY

from .machine_service import IMachineService
from .model import CheckFiducial, State
from .values import MeasureOptions


@dataclass(kw_only=True, slots=True)
class CheckFiducialService(ChangeNotifier):
    check: CheckFiducial
    machine: IMachineService

    on_complete: Final[Emitter[CheckFiducial]] = field(init=False, repr=False, default_factory=Emitter)

    def __post_init__(self):
        self.jogger = JoggerXY(
            name="head:xy",
            robot=self.machine.create_fiducial_robot(),
        )

    @notify_listeners
    def prepare(self):
        self.check.prepare()

    @notify_listeners
    def move_to_start(self):
        xy = self.check.start_moving_to_start()
        self.notify_listeners()

        self.jogger.move(xy, save=True)

        self.check.finish_moving_to_start()

    @notify_listeners
    def measure(self):
        check = self.check
        machine = self.machine
        jogger = self.jogger

        if self.check.state == State.PREPARED:
            self.move_to_start()

        check.start_measuring()
        self.notify_listeners()

        with jogger.checkpoint() as commit:
            result = machine.measure_fiducial(
                xy=jogger.position,
                options=check.options,
            )

            if check.finish_measuring(result):
                commit()

    @notify_listeners
    def adjust_xy(self, xy: Vec2):
        self.jogger.move(xy)
        self.check.adjust_xy(xy)

    @notify_listeners
    def adjust_options(self, options: MeasureOptions):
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
