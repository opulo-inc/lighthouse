# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.cameraio import CameraName
from glimmer.common.geometry import Vec2D
from glimmer.common.simple_observable_state import SimpleObservableState
from glimmer.pnp.calibration.bottom_camera_calibration import BottomCameraCalibration
from glimmer.pnp.types import PickAndPlaceSettings, PickAndPlaceState
from glimmer.pnp.vision import nozzle_detection_validation
from glimmer.vision import VisionImage


class PnPStub:
    def __init__(self):
        super().__init__()
        self.settings = PickAndPlaceSettings()
        self.state, self.set_state, self.update_state, self.on_state_changed = SimpleObservableState.create(
            PickAndPlaceState()
        )
        self.snapshots: list[VisionImage] = []

    def move_nozzle_xy(self, nozzle: str, x: float, y: float, *, safe_z: bool = True) -> Vec2D:
        destination = Vec2D(x, y)
        self.update_state(machine_position=destination, head_position=destination)
        return destination

    def take_snapshot(self, camera: CameraName, *, settle_time: float = 0.2, save_as: str | None = None) -> VisionImage:
        return self.snapshots.pop(0)

    def save_settings(self):
        pass


def test_bottom_camera_calibration():
    dataset = nozzle_detection_validation.load_dataset(["n045"])["n045"]
    central_gt = list(dataset.values())[6]
    central_gt_camera = central_gt.image.camera_pose

    pnp = PnPStub()
    pnp.settings.bottom_camera.position = central_gt_camera.position

    cal = BottomCameraCalibration(
        pnp=pnp,  # pyright: ignore[reportArgumentType]  # TODO: Remove once a real PickAndPlaceStub is created.
        nozzle="left",
        seek_iterations=1,
        pattern_size=4,  # NOTE: Reference dataset is taken with a 4 mm pattern size.
    )

    # Step 0 - make sure PNP is homed
    pnp.update_state(xy_offset=Vec2D(0, 0), xy_calibrated=True)

    cal.step_0_check_state()

    # Step 1 - seek bottom camera by moving the nozzle to its center.
    # The reference image is chosen to be (essentially) dead center, so it should take one snapshot and return more or
    # less the starting position.

    pnp.snapshots = [central_gt.image.copy()]

    cal.step_1_seek_nozzle_to_camera_center()

    assert cal.measured_camera_position is not None
    assert cal.measured_camera_position.is_close(central_gt_camera.position, 1e-4)

    # Step 2 - take and measure calibration images at different nozzle positions and calculate a camera matrix.
    # Reference images are in the same diamond pattern expected by take_calibration_images.
    # Should return a matrix close enough to our known dataset's matrix.

    pnp.snapshots = [gt.image for gt in dataset.values()]

    cal.step_2_measure_camera_transform()

    assert len(cal._world_positions) == len(cal._image_positions) == len(dataset)  # pyright: ignore[reportPrivateUsage]

    calculated = cal.calculated_pose
    assert calculated is not None
    assert calculated.pixels_per_mm == pytest.approx(central_gt_camera.pixels_per_mm, rel=1e-2)
    assert calculated.position.is_close(central_gt_camera.position, rel=1e-3)

    # Step 3 - apply the results to the pnp config.
    cal.step_3_apply_results()

    assert pnp.settings.bottom_camera.matrix == calculated.camera.forward
