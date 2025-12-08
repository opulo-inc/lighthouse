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
from .model import CheckBottomCamera, State
from .values import MeasureNozzleOptions


@dataclass(kw_only=True, slots=True)
class CheckBottomCameraService(ChangeNotifier):
    machine: IMachineService
    check: CheckBottomCamera = field(default_factory=CheckBottomCamera)

    on_position_confirmed: Final[Emitter[Vec3]] = field(init=False, repr=False, default_factory=Emitter)
    on_pixels_per_mm_confirmed: Final[Emitter[float]] = field(init=False, repr=False, default_factory=Emitter)
    on_complete: Final[Emitter[CheckBottomCamera]] = field(init=False, repr=False, default_factory=Emitter)

    def __post_init__(self):
        self.jogger = JoggerXYZ(
            name="bottom-camera:xy",
            robot=self.machine.create_bottom_camera_robot(),
        )

    @notify_listeners
    def prepare(self):
        machine = self.machine

        position = machine.get_bottom_camera_position()
        pixels_per_mm = machine.get_bottom_camera_pixels_per_mm()

        self.check.prepare(
            position=position,
            pixels_per_mm=pixels_per_mm,
        )

    @notify_listeners
    def move_to_start(self):
        start_position = self.check.start_moving_to_start()
        self.notify_listeners()

        self.jogger.move(start_position)

        self.check.finish_moving_to_start()

    @notify_listeners
    def measure_position(self):
        check = self.check
        machine = self.machine
        jogger = self.jogger

        if check.state == State.PREPARED:
            self.move_to_start()

        check.start_measuring_position()
        self.notify_listeners()

        with jogger.checkpoint() as commit:
            result = machine.measure_bottom_camera_position(
                starting_position=jogger.position.xy,
                options=check.options,
            )

            if check.finish_measuring_position(result):
                commit()

    @notify_listeners
    def adjust_position(self, position: Vec2 | Vec3):
        assert self.check.can_adjust_position

        if isinstance(position, Vec2):
            position = Vec3(position, self.jogger.position.z)

        self.jogger.move(position)

        self.check.adjust_position(position)

    @notify_listeners
    def adjust_options(self, options: MeasureNozzleOptions):
        self.check.adjust_options(options=options)

    @notify_listeners
    def confirm_measured_position(self):
        confirmed_position = self.check.confirm_measured_position()
        self.machine.set_bottom_camera_position(confirmed_position)
        self.on_position_confirmed.fire(confirmed_position)

    @notify_listeners
    def confirm_manual_position(self):
        confirmed_position = self.check.confirm_manual_position()
        self.machine.set_bottom_camera_position(confirmed_position)
        self.on_position_confirmed.fire(confirmed_position)

    @notify_listeners
    def measure_pixels_per_mm(self):
        check = self.check
        machine = self.machine
        jogger = self.jogger

        check.start_measuring_pixels_per_mm()
        self.notify_listeners()

        with jogger.checkpoint() as commit:
            result = machine.measure_bottom_camera_pixels_per_mm(
                starting_position=jogger.position.xy,
                options=check.options,
            )

            if check.finish_measuring_pixels_per_mm(result):
                commit()

    @notify_listeners
    def confirm_measured_pixels_per_mm(self):
        pixels_per_mm = self.check.confirm_measured_pixels_per_mm()

        self.machine.set_bottom_camera_pixels_per_mm(pixels_per_mm)

        self.on_pixels_per_mm_confirmed.fire(pixels_per_mm)

        self._complete()

    @notify_listeners
    def confirm_manual_pixels_per_mm(self):
        pixels_per_mm = self.check.confirm_manual_pixels_per_mm()

        self.machine.set_bottom_camera_pixels_per_mm(pixels_per_mm)

        self.on_pixels_per_mm_confirmed.fire(pixels_per_mm)

        self._complete()

    def _complete(self):
        self.on_complete.fire(self.check)

    @notify_listeners
    def skip(self):
        self.check.skip()
        self.on_complete.fire(self.check)
