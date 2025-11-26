# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.events import Emitter
from glimmer.common.geometry.vec2 import Vec2
from glimmer.dogfood.app.common.jogger.jogger import JoggerXY

from .machine_service import IMachineService
from .model import CheckVisualHome, State
from .values import MeasureOptions


@dataclass(kw_only=True, slots=True)
class CheckVisualHomeService(ChangeNotifier):
    machine: IMachineService
    check_visual_home: CheckVisualHome = field(default_factory=CheckVisualHome)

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
        self.check_visual_home.prepare(
            rough_xy=xy,
            was_previously_homed=was_previously_homed,
        )

    @notify_listeners
    def move_to_start(self):
        m = self.check_visual_home
        jogger = self.jogger

        assert m.rough_xy is not None, "must call prepare() first"

        m.start_moving_to_start()
        self.notify_listeners()

        jogger.move(m.rough_xy)

        m.finish_moving_to_start()

    @notify_listeners
    def measure(self):
        m = self.check_visual_home
        machine = self.machine
        jogger = self.jogger

        if m.state == State.PREPARED:
            self.move_to_start()

        m.start_measuring()
        self.notify_listeners()

        with jogger.checkpoint() as commit:
            result = machine.measure_visual_home(
                xy=jogger.position,
                options=m.options,
            )

            if m.finish_measuring(result):
                commit()

    @notify_listeners
    def adjust_xy(self, xy: Vec2):
        self.jogger.move(xy)
        self.check_visual_home.adjust_xy(xy)

    @notify_listeners
    def adjust_options(self, options: MeasureOptions):
        self.check_visual_home.adjust_options(options=options)

    @notify_listeners
    def confirm_measured(self):
        self.check_visual_home.confirm_measured()
        self.on_complete.fire(self.check_visual_home)

    @notify_listeners
    def confirm_manual(self):
        self.check_visual_home.confirm_manual()
        self.on_complete.fire(self.check_visual_home)

    @notify_listeners
    def skip(self):
        self.check_visual_home.skip()
        self.on_complete.fire(self.check_visual_home)
