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
from .model import CheckVisualHome, State
from .values import MeasureFiducialOptions


@dataclass(kw_only=True, slots=True)
class CheckVisualHomeService(ChangeNotifier):
    machine: IMachineService
    check: CheckVisualHome = field(default_factory=CheckVisualHome)

    on_complete: Final[Emitter[CheckVisualHome]] = field(init=False, repr=False, default_factory=Emitter)

    def __post_init__(self):
        self.jogger = JoggerXY(
            name="head:xy",
            robot=self.machine.create_visual_home_robot(),
        )

    @notify_listeners
    def prepare(self):
        xy = self.machine.rough_visual_home_xy()
        was_previously_homed = self.machine.is_visually_homed()
        self.check.prepare(
            rough_xy=xy,
            was_previously_homed=was_previously_homed,
        )

    @notify_listeners
    def move_to_start(self):
        assert self.check.rough_xy is not None, "must call prepare() first"

        self.check.start_moving_to_start()
        self.notify_listeners()

        self.jogger.move(self.check.rough_xy, save=True)

        self.check.finish_moving_to_start()

    @notify_listeners
    def measure(self):
        check = self.check
        machine = self.machine
        jogger = self.jogger

        if check.state == State.PREPARED:
            self.move_to_start()

        check.start_measuring()
        self.notify_listeners()

        with jogger.checkpoint() as commit:
            result = machine.measure_visual_home(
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
    def adjust_options(self, options: MeasureFiducialOptions):
        self.check.adjust_options(options=options)

    @notify_listeners
    def confirm_measured(self):
        xy = self.check.confirm_measured()
        self._confirm(xy)

    @notify_listeners
    def confirm_manual(self):
        xy = self.check.confirm_manual()
        self._confirm(xy)

    def _confirm(self, xy: Vec2):
        self.machine.confirm_visual_home(xy)
        self.on_complete.fire(self.check)

    @notify_listeners
    def skip(self):
        self.check.skip()
        self.on_complete.fire(self.check)
