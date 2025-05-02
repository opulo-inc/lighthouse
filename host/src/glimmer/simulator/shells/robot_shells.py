# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass, field

from glimmer.common.canvas2d import IImageBitmap
from glimmer.common.geometry import Vec2, Vec3
from glimmer.simulator.models import LumenModel, NozzleModel
from glimmer.simulator.simulator import Simulator
from glimmer.simulator.visualizer import Visualizer
from glimmer.vision import VisionImage


@dataclass(kw_only=True, slots=True)
class BaseSimulatedRobot:
    """Common bits used by all 'robots' that use the Lumen simulator."""

    simulator_: Simulator = field(default_factory=Simulator)
    is_homed_: bool = True
    is_xy_calibrated_: bool = True

    @property
    def lumen_(self) -> LumenModel:
        return self.simulator_.lumen

    @property
    def visualizer_(self) -> Visualizer:
        return self.simulator_.visualizer

    def is_homed(self) -> bool:
        return self.is_homed_

    def is_xy_calibrated(self) -> bool:
        return self.is_xy_calibrated_

    def head_position(self) -> Vec2:
        return self.lumen_.xy()

    def bottom_camera_position(self) -> Vec2:
        return self.lumen_.bottom_camera_xyz().xy

    def move_camera(self, x: float, y: float) -> None:
        self.lumen_.move_xyz(Vec3(x, y, self.lumen_.safe_z()))

    def move_safe_z(self) -> None:
        self.lumen_.move_safe_z()

    def homing_fiducial_position(self) -> Vec2:
        return self.lumen_.datum_xy()

    def capture_top_image(self) -> VisionImage:
        return self.visualizer_.render_top()

    def capture_bottom_image(self) -> VisionImage:
        return self.visualizer_.render_bottom()

    def render_overview(self) -> IImageBitmap:
        return self.visualizer_.render_overview()


@dataclass(kw_only=True, slots=True)
class SimulatedCameraRobot(BaseSimulatedRobot):
    """Basic simulated robot that moves the camera around."""

    def move(self, x: float, y: float) -> None:
        return self.move_camera(x, y)

    def capture_image(self) -> VisionImage:
        return self.capture_top_image()


@dataclass(kw_only=True, slots=True)
class SimulatedNozzleRobot(BaseSimulatedRobot):
    """Basic simulated robot that moves a nozzle around."""

    nozzle_model_: NozzleModel

    @classmethod
    def create_left(cls, simulator: Simulator | None = None, **kwargs):
        if simulator is None:
            simulator = Simulator()
        return cls(simulator_=simulator, nozzle_model_=simulator.lumen.left_nozzle, **kwargs)

    @classmethod
    def create_right(cls, simulator: Simulator | None = None, **kwargs):
        if simulator is None:
            simulator = Simulator()
        return cls(simulator_=simulator, nozzle_model_=simulator.lumen.right_nozzle, **kwargs)

    def move(self, x: float, y: float) -> None:
        self.nozzle_model_.move_safe_z()
        self.nozzle_model_.move_xy((x, y))

    def move_relative(self, x: float, y: float) -> None:
        xy = self.nozzle_model_.xy()
        self.move(*(xy + Vec2(x, y)))

    def move_z(self, z: float) -> None:
        self.nozzle_model_.move_z(z)

    def rotate(self, a: float) -> None:
        self.nozzle_model_.move_r(a)

    def move_nozzle_to_homing_fiducial(self) -> None:
        self.move(*self.lumen_.datum_xy())

    def capture_image(self) -> VisionImage:
        return self.capture_bottom_image()
