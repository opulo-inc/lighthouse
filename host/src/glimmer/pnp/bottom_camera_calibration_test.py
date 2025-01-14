# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.cameraio import CameraName
from glimmer.common.math import Vec2D
from glimmer.common.simple_observable_state import SimpleObservableState
from glimmer.vision import VisionImage, nozzle_detection_validation

from .bottom_camera_calibration import BottomCameraCalibration
from .types import PickAndPlaceConfig, PickAndPlaceState


class PnPStub:
    def __init__(self):
        super().__init__()
        self.config = PickAndPlaceConfig()
        self.state, self.set_state, self.update_state, self.on_state_changed = SimpleObservableState.create(
            PickAndPlaceState()
        )
        self.snapshots: list[VisionImage] = []

    def move_nozzle_xy(self, nozzle: str, x: float, y: float, *, safe_z: bool = True) -> Vec2D:
        destination = Vec2D(x, y)
        self.update_state(machine_location=destination, head_location=destination)
        return destination

    def take_snapshot(self, camera: CameraName, *, settle_time: float = 0.2, save_as: str | None = None) -> VisionImage:
        return self.snapshots.pop(0)


def test_bottom_camera_calibration():
    dataset = nozzle_detection_validation.load_nozzle_reference_dataset("n045")
    central_dataset_item = dataset.items[6]

    pnp = PnPStub()
    pnp.config.bottom_camera.location = dataset.camera_transform.world_location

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
    # less the starting location.

    pnp.snapshots = [central_dataset_item.img]

    cal.step_1_seek_nozzle_to_camera_center()

    assert cal.measured_camera_location is not None
    assert cal.measured_camera_location.is_close(dataset.camera_transform.world_location, 1e-4)

    # Step 2 - take and measure calibration images at different nozzle locations and calculate a camera matrix.
    # Reference images are in the same diamond pattern expected by take_calibration_images.
    # Should return a matrix close enough to our known dataset's matrix.

    pnp.snapshots = [item.img for item in dataset.items]

    cal.step_2_measure_camera_transform()

    assert len(cal._world_locations) == len(cal._image_locations) == len(dataset.items)  # pyright: ignore[reportPrivateUsage]

    measured = cal.measured_absolute_camera_transform
    assert measured is not None
    assert measured.pixels_per_mm == pytest.approx(dataset.camera_transform.pixels_per_mm, rel=1e-2)
    assert measured.world_location.is_close(dataset.camera_transform.world_location, rel=1e-3)

    centered = cal.measured_centered_camera_transform
    assert centered is not None

    # Step 3 - apply the results to the pnp config.
    cal.step_3_apply_results()

    assert pnp.config.bottom_camera.matrix == centered.matrix
