# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass, field

from glimmer.common.geometry import Vec2D
from glimmer.simulator.lumen_simulator import LumenSimulatorState
from glimmer.simulator.visualizer import Visualizer


@dataclass(kw_only=True, slots=True)
class BaseSimulatedNozzleRobot:
    """Base class for using the simulator to test nozzle-centric calibrators."""

    state_: LumenSimulatorState = field(default_factory=LumenSimulatorState)
    visualizer_: Visualizer = field(default_factory=Visualizer)
    nozzle_offset_: Vec2D | None = None

    def head_position(self) -> Vec2D:
        return self.state_.xy()

    def nozzle_offset(self) -> Vec2D:
        return self.nozzle_offset_ if self.nozzle_offset_ is not None else Vec2D.create(self.state_.left_offset)

    def move_camera(self, x: float, y: float) -> None:
        self.state_.x_axis = x
        self.state_.y_axis = y
        self.state_.z_axis = self.state_.safe_z()

    def move(self, x: float, y: float) -> None:
        xy = Vec2D(x, y) - self.nozzle_offset()
        self.state_.x_axis = xy.x
        self.state_.y_axis = xy.y
        self.state_.z_axis = self.state_.safe_z()

    def move_z(self, z: float) -> None:
        self.state_.z_axis = z

    def move_safe_z(self) -> None:
        self.state_.z_axis = self.state_.safe_z()

    def move_nozzle_to_homing_fiducial(self) -> None:
        self.move(*self.state_.datum_board_position)

    def save_nozzle_offset(self, offset: Vec2D) -> None:
        self.nozzle_offset_ = offset
