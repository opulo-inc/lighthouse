# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass, field

from glimmer.common.canvas2d import IImageBitmap
from glimmer.common.geometry import Vec2, Vec2Like
from glimmer.pnp import fiducial_seeker
from glimmer.pnp.vision.fiducial_detection import FiducialDetectionFn, FiducialDetector
from glimmer.pnp.visual_seeker import VisualSeeker
from glimmer.simulator import SimulatorState, Visualizer
from glimmer.vision import VisionImage


@dataclass(kw_only=True, slots=True)
class BasicSimulatedRobot:
    """Common bits used by all 'robots' that use the Lumen simulator."""

    state_: SimulatorState = field(default_factory=SimulatorState)
    visualizer_: Visualizer = field(default_factory=Visualizer)
    is_homed_: bool = True
    is_xy_calibrated_: bool = True

    def is_homed(self) -> bool:
        return self.is_homed_

    def is_xy_calibrated(self) -> bool:
        return self.is_xy_calibrated_

    def head_position(self) -> Vec2:
        return self.state_.xy()

    def move_camera(self, x: float, y: float) -> None:
        self.state_.x_axis = x
        self.state_.y_axis = y
        self.state_.z_axis = self.state_.safe_z()

    def move_safe_z(self) -> None:
        self.state_.z_axis = self.state_.safe_z()

    def homing_fiducial_position(self) -> Vec2:
        return Vec2(self.state_.datum_board_position)

    def capture_top_image(self) -> VisionImage:
        return self.visualizer_.capture_top_image(self.state_)

    def capture_bottom_image(self) -> VisionImage:
        return self.visualizer_.capture_top_image(self.state_)

    def render_overview(self) -> IImageBitmap:
        return self.visualizer_.render_overview(self.state_).to_image()


@dataclass(kw_only=True, slots=True)
class SimulatedCameraRobot(BasicSimulatedRobot):
    """Basic simulated robot that moves the camera around."""

    state_: SimulatorState = field(default_factory=SimulatorState)
    visualizer_: Visualizer = field(default_factory=Visualizer)

    def move(self, x: float, y: float) -> None:
        return self.move_camera(x, y)

    def capture_image(self) -> VisionImage:
        return self.capture_top_image()

    def create_fiducial_seeker(
        self, *, detection_fn: FiducialDetectionFn | None = None, save_timelines: bool = False
    ) -> VisualSeeker:
        if detection_fn is None:
            detection_fn = FiducialDetector()

        return fiducial_seeker.create_fiducial_seeker(
            move_fn=self.move_camera,
            capture_image_fn=self.capture_top_image,
            detection_fn=detection_fn,
            save_timelines="fiducial.png" if save_timelines else False,
        )


@dataclass(kw_only=True, slots=True)
class SimulatedNozzleRobot(BasicSimulatedRobot):
    """Base class for using the simulator to test nozzle-centric calibrators."""

    state_: SimulatorState = field(default_factory=SimulatorState)
    visualizer_: Visualizer = field(default_factory=Visualizer)
    nozzle_offset_: Vec2Like | None = None

    def nozzle_offset(self) -> Vec2:
        return Vec2(self.nozzle_offset_ or self.state_.left_nozzle.offset)

    def move(self, x: float, y: float) -> None:
        xy = Vec2(x, y) - self.nozzle_offset()
        self.state_.x_axis = xy.x
        self.state_.y_axis = xy.y
        self.state_.z_axis = self.state_.safe_z()

    def move_relative(self, x: float, y: float) -> None:
        xy = self.state_.left_nozzle.position()
        self.move(*(xy + Vec2(x, y)))

    def move_z(self, z: float) -> None:
        self.state_.z_axis = z

    def rotate(self, a: float) -> None:
        self.state_.a_axis = a

    def move_nozzle_to_homing_fiducial(self) -> None:
        self.move(*self.state_.datum_board_position)

    def save_nozzle_offset(self, offset: Vec2) -> None:
        self.nozzle_offset_ = offset

    def bottom_camera_position(self) -> Vec2:
        return self.state_.bottom_camera.position()

    def capture_image(self) -> VisionImage:
        return self.capture_bottom_image()
