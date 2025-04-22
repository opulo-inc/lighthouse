# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass, field

from glimmer.common.geometry import Vec2, Vec2Like
from glimmer.simulator import SimulatorState, Visualizer
from glimmer.vision import VisionImage


@dataclass(kw_only=True, slots=True)
class BaseSimulatedNozzleRobot:
    """Base class for using the simulator to test nozzle-centric calibrators."""

    state_: SimulatorState = field(default_factory=SimulatorState)
    visualizer_: Visualizer = field(default_factory=Visualizer)
    nozzle_offset_: Vec2Like | None = None

    def head_position(self) -> Vec2:
        return self.state_.xy()

    def nozzle_offset(self) -> Vec2:
        return Vec2(self.nozzle_offset_ or self.state_.left_nozzle.offset)

    def move_camera(self, x: float, y: float) -> None:
        self.state_.x_axis = x
        self.state_.y_axis = y
        self.state_.z_axis = self.state_.safe_z()

    def move(self, x: float, y: float) -> None:
        xy = Vec2(x, y) - self.nozzle_offset()
        self.state_.x_axis = xy.x
        self.state_.y_axis = xy.y
        self.state_.z_axis = self.state_.safe_z()

    def rotate(self, a: float) -> None:
        self.state_.a_axis = a

    def move_z(self, z: float) -> None:
        self.state_.z_axis = z

    def move_safe_z(self) -> None:
        self.state_.z_axis = self.state_.safe_z()

    def move_nozzle_to_homing_fiducial(self) -> None:
        self.move(*self.state_.datum_board_position)

    def save_nozzle_offset(self, offset: Vec2) -> None:
        self.nozzle_offset_ = offset

    def bottom_camera_position(self) -> Vec2:
        return self.state_.bottom_camera.position()

    def capture_bottom_image(self) -> VisionImage:
        return self.visualizer_.capture_bottom_image(self.state_)

    def capture_top_image(self) -> VisionImage:
        return self.visualizer_.capture_top_image(self.state_)
