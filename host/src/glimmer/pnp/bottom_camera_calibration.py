# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Helpers for automated bottom camera calibration
"""

from glimmer.common import logging
from glimmer.common.canvas2d.types import IImageBitmap
from glimmer.common.math import Vec2D
from glimmer.vision import Annotator, VisionImage, find_circles_with_known_diameter

from .errors import InvalidStateCalibrationError, MeasurementError
from .pnp import PickAndPlace
from .visual_seek import VisualSeeker


class BottomCameraCalibration:
    def __init__(self, pnp: PickAndPlace, nozzle: str):
        super().__init__()
        self.pnp = pnp
        self.nozzle = nozzle
        self.camera = self.pnp.config.bottom_camera
        self.initial_location = self.camera.location
        self.found_location = None
        self._image_count = 0
        self._log = logging.bind(prefix="bottom-camera-calibration")

    def _save_image(self, img: Annotator | IImageBitmap):
        img.save(f"bottom-camera-calibration-{self._image_count}.webp")
        self._image_count += 1

    def step_0_check_state(self):
        if not self.pnp.state().xy_calibrated:
            msg = "must be homed and x/y calibrated"
            raise InvalidStateCalibrationError(msg)

        # TODO: Check for fine nozzle offset calibration?

    def step_1_seek_nozzle(self):
        self.step_0_check_state()

        pnp = self.pnp

        def move_fn(x, y):
            return self.pnp.move(x, y, safe_z=True)

        def measure_fn():
            snapshot = pnp.take_snapshot("bottom", save_as="snapshot.webp")
            return self.measure_nozzle(snapshot)

        seeker = VisualSeeker(move=move_fn, measure=measure_fn)
        result = seeker.seek(starting_location=self.initial_location, iterations=3)
        self.found_location = result.final_location

        self._log.success(
            f"found camera center location using {self.nozzle} nozzle",
            initial=self.initial_location,
            found=self.found_location,
        )

        return self.found_location

    def measure_nozzle(self, snapshot: IImageBitmap):
        # TODO: This doesn't work well yet, needs to be replaced by the contour method.
        snapshot = VisionImage(snapshot)
        camera = self.camera.camera_space()

        diameter_px = camera.to_px(1.1)

        circles = find_circles_with_known_diameter(
            snapshot,
            diameter=diameter_px,
            margin=0.2,
            sort="distance_from_center",
        )

        self._log.debug(f"found {len(circles)} possible circles")

        if not circles:
            msg = "Nozzle not found"
            raise MeasurementError(msg)

        nozzle_location = camera.to_mm(circles[0])

        ann = Annotator(snapshot)
        ann.annotate(camera)
        ann.annotate(nozzle_location)
        self._save_image(ann)

        return self.initial_location - nozzle_location.world.xy

    def step_2_take_calibration_images(self):
        if self.found_location is None:
            raise InvalidStateCalibrationError()

        imgs = []
        spread = 2

        diamond_pattern = [
            # A diamond-like pattern:
            #      *                0
            #    * * *            1 2 3
            #  * * * * *        4 5 6 7 8
            #    * * *            9 a b
            #      *                c
            # first row
            (+0, +2),
            # second row
            (-1, +1),
            (+0, +1),
            (+1, +1),
            # third row
            (-2, +0),
            (-1, +0),
            (+0, +0),
            (+1, +0),
            (+2, +0),
            # forth row
            (-1, -1),
            (+0, -1),
            (+1, -1),
            # fifth row
            (+0, -2),
        ]

        coords = [self.found_location + Vec2D(x * spread, y * spread) for x, y in diamond_pattern]

        for n, (x, y) in enumerate(coords):
            self.pnp.move(x, y, safe_z=True)
            snapshot = self.pnp.take_snapshot("bottom", save_as=f"snapshot-n-{n}-x-{x:0.3f}-y-{y:0.3f}.webp")
            imgs.append((x, y, snapshot))

        self._log.success("took calibration images")
