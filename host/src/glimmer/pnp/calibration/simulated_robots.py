# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import random
from dataclasses import dataclass
from typing import override

from glimmer import simulator
from glimmer.common.geometry import Vec2, Vec2Like
from glimmer.pnp.fiducial_seeker import create_fiducial_seeker
from glimmer.pnp.vision.fiducial_detection import FiducialDetectionFn, FiducialDetector
from glimmer.pnp.visual_seeker import VisualSeeker


class BaseSimulatedRobot(simulator.BaseSimulatedRobot):
    pass


@dataclass(kw_only=True, slots=True)
class SimulatedCameraRobot(simulator.SimulatedCameraRobot):
    def create_fiducial_seeker(self, *, detection_fn: FiducialDetectionFn | None = None) -> VisualSeeker:
        if detection_fn is None:
            detection_fn = FiducialDetector()

        return create_fiducial_seeker(
            move_fn=self.move_camera, capture_image_fn=self.capture_top_image, detection_fn=detection_fn
        )


@dataclass(kw_only=True, slots=True)
class SimulatedNozzleRobot(simulator.SimulatedNozzleRobot):
    """Extends the basic simulated nozzle robot with features for testing calibrating nozzle offset."""

    # This allows the working nozzle offset to different from the "real" offset in the model.
    nozzle_offset_: Vec2Like | None = None
    wobble_: float | None = None

    def nozzle_offset(self) -> Vec2:
        return Vec2(self.nozzle_offset_ or self.nozzle_.offset)

    @override
    def move(self, x: float, y: float) -> None:
        self.lumen_.move_safe_z()

        dst = Vec2(x, y) - self.nozzle_offset()

        if self.wobble_:
            wobble = Vec2(random.uniform(0.0001, self.wobble_), 0).rotate(random.uniform(0, 360))
            dst += wobble

        self.lumen_.move_xy(dst)

    @override
    def move_relative(self, x: float, y: float) -> None:
        xy = self.lumen_.xy() + self.nozzle_offset()
        self.move(*(xy + Vec2(x, y)))

    def save_nozzle_offset(self, offset: Vec2) -> None:
        self.nozzle_offset_ = offset
