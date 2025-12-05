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
        rough_position = self.machine.rough_visual_home_position()
        was_previously_homed = self.machine.is_visually_homed()
        self.check.prepare(
            rough_position=rough_position,
            was_previously_homed=was_previously_homed,
        )

    @notify_listeners
    def move_to_start(self):
        assert self.check.initial_position is not None, "must call prepare() first"

        self.check.start_moving_to_start()
        self.notify_listeners()

        self.jogger.move(self.check.initial_position, save=True)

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
                starting_position=jogger.position,
                options=check.options,
            )

            if check.finish_measuring(result):
                commit()

    @notify_listeners
    def adjust_position(self, position: Vec2):
        self.jogger.move(position)
        self.check.adjust_position(position)

    @notify_listeners
    def adjust_options(self, options: MeasureFiducialOptions):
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
        self.machine.confirm_visual_home(position)
        self.on_complete.fire(self.check)

    @notify_listeners
    def skip(self):
        self.check.skip()
        self.on_complete.fire(self.check)
