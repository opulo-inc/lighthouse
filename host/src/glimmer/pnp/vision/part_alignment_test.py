# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.common.geometry import Angle, OBBox2D, Vec2D
from glimmer.common.geometry.camera_pose import CameraPose
from glimmer.pnp.vision.part_detection import PartDetectionResult
from glimmer.vision.image import VisionImage

from .part_alignment import PartAligner, PartAlignmentFailure, PartAlignmentResult, solve_alignment

camera_pose = CameraPose.create_from_known_properties(image_size=(1280, 720), position=(0, 0), pixels_per_mm=10)


def test_solve_alignment_idempotent():
    # This tests the constraint that `solve_alignment()` should be idempotent - that is, it should end up with a
    # "no-op" motion plan that has no rotation and translation when the part is already posed correctly.

    for n in range(360):
        target_rotation = Angle(degrees=n)
        obb = OBBox2D((0, 0), (5, 10), target_rotation)
        detected = PartDetectionResult.create_from_camera_space(obb, camera_pose=camera_pose)

        result = solve_alignment(
            detected=detected,
            target_rotation=target_rotation,
            nozzle_position=Vec2D(0, 0),
            nozzle_rotation=Angle(degrees=0),
        )

        assert result.delta_position == (0, 0)
        assert result.delta_rotation.degrees == 0


def test_solve_alignment_angular_error():
    # This tests `solve_alignment()` with the part having *only* angular error and no positional error. In this case,
    # the resulting motion plan should only rotate and should rotate exactly `-1 * angular error`.
    #
    # This case runs through 360° and checks `solve_alignment()` with angular error of -44° and +44°, which is right at
    # the edge of what it's designed to handle.

    for n in range(360):
        target_rotation = Angle(degrees=n)
        for j in (-40, +40):
            angular_error = Angle(degrees=j)
            obb = OBBox2D((0, 0), (5, 10), target_rotation + angular_error)
            detected = PartDetectionResult.create_from_camera_space(obb, camera_pose=camera_pose)

            result = solve_alignment(
                detected=detected,
                target_rotation=target_rotation,
                nozzle_position=Vec2D(0, 0),
                nozzle_rotation=Angle(degrees=0),
            )

            assert result.delta_position == (0, 0)
            assert result.delta_rotation == -angular_error


def test_solve_alignment_angular_error_range():
    # Like the previous test, but explicitly tests what happens when angular error is outside of the ±45° range. In
    # these cases, `solve_alignment()` should snap to the nearest 90° multiple of target_rotation.
    #
    # This case keeps the target rotation at 0° and sweeps the angular error from -360° to +360° and checks that the
    # result snaps to a multiple of 90°.

    target_rotation = Angle(degrees=0)

    for j in range(-360, 360):
        angular_error = Angle(degrees=j)
        obb = OBBox2D((0, 0), (5, 10), target_rotation + angular_error)
        detected = PartDetectionResult.create_from_camera_space(obb, camera_pose=camera_pose)

        result = solve_alignment(
            detected=detected,
            target_rotation=target_rotation,
            nozzle_position=Vec2D(0, 0),
            nozzle_rotation=Angle(degrees=0),
        )

        assert result.delta_position == (0, 0)
        assert abs(result.delta_rotation.degrees) <= 45
        assert abs(obb.rotation + result.delta_rotation).degrees % 90 == 0


def test_solve_alignment_positional_error():
    # This tests `solve_alignment()` with the part having *only* positional error and no angular error. In this case,
    # the motion plan should only translate and it should translate to exactly `-1 * positional error`.
    #
    # This case runs through 360° and tests positional errors in four different directions.

    for n in range(360):
        target_rotation = Angle(degrees=n)
        for j in (0, 90, 180, 270):
            positional_error = Angle(degrees=j).direction().scale(5)
            obb = OBBox2D(positional_error, (5, 10), target_rotation)
            detected = PartDetectionResult.create_from_camera_space(obb, camera_pose=camera_pose)

            result = solve_alignment(
                detected=detected,
                target_rotation=target_rotation,
                nozzle_position=Vec2D(0, 0),
                nozzle_rotation=Angle(degrees=0),
            )

            assert result.delta_position == -positional_error
            assert result.delta_rotation.degrees == 0


def test_solve_alignment_combined_error():
    # This tests `solve_alignment()` with a combined angular and positional error.
    #
    # This is difficult to visualize, since `solve_alignment()` tries to approximate the real kinematics where rotation
    # happens around the nozzle tip. This test sets up a scenario where the part is off by (5, 0) and 22.5°. The
    # resulting motion needs to rotate by -22.5° **then** address the remaining positional error. When the nozzle
    # rotates -22.5° to correct for the angular error, the part's center will also rotate around the nozzle tip.
    # Since the center starts at (5, 0) so it ends up at (4.6, -1.9), therefore, the nozzle should move by (-4.6, 1.9)
    # to center the part.

    target_rotation = Angle(degrees=0)
    obb = OBBox2D((5, 0), (10, 10), target_rotation + Angle(degrees=22.5))
    detected = PartDetectionResult.create_from_camera_space(obb, camera_pose=camera_pose)

    result = solve_alignment(
        detected=detected,
        target_rotation=target_rotation,
        nozzle_position=Vec2D(0, 0),
        nozzle_rotation=Angle(degrees=0),
    )

    assert result.delta_position.is_close((-4.6, 1.9), 1e-2)
    assert result.delta_rotation.degrees == -22.5


class HostStub:
    def __init__(self):
        super().__init__()
        self.moves = []
        self.snapshots = []
        self.detect_results = []

    def move(self, xy: Vec2D, a: Angle):
        self.moves.append((xy, a))

    def snapshot(self) -> VisionImage:
        return self.snapshots.pop(0)

    def detect(self, img: VisionImage) -> PartDetectionResult | None:
        return self.detect_results.pop(0)


def make_aligner():
    # move_fn = mock.create_autospec(MoveFn, instance=True)
    # snapshot_fn = mock.create_autospec(SnapshotFn, instance=True)
    # detect_fn = mock.create_autospec(PartDetectionFn, instance=True)
    host = HostStub()
    aligner = PartAligner(move_fn=host.move, snapshot_fn=host.snapshot, detect_fn=host.detect)
    return host, aligner


def test_part_aligner_align_once_no_op():
    host, aligner = make_aligner()

    host.snapshots = [VisionImage.create(1, 1, camera_pose=camera_pose)]
    host.detect_results = [
        PartDetectionResult.create_from_camera_space(
            OBBox2D((0, 0), (5, 10), Angle(degrees=0)),
            camera_pose,
        )
    ]

    result = aligner.align_once(
        target_rotation=Angle(degrees=0),
        nozzle_position=Vec2D(0, 0),
        nozzle_rotation=Angle(degrees=0),
    )

    assert isinstance(result, PartAlignmentResult)
    assert result.delta_position == (0, 0)
    assert result.delta_rotation.degrees == 0
    assert aligner.results == [result]
    assert host.moves == [(Vec2D(0, 0), Angle(degrees=0))]


def test_part_aligner_align_once_detection_failure():
    host, aligner = make_aligner()

    host.snapshots = [VisionImage.create(1, 1, camera_pose=camera_pose)]
    host.detect_results = [None]

    result = aligner.align_once(
        target_rotation=Angle(degrees=0),
        nozzle_position=Vec2D(0, 0),
        nozzle_rotation=Angle(degrees=0),
    )

    assert isinstance(result, PartAlignmentFailure)
    assert aligner.results == [result]
    assert host.moves == [(Vec2D(0, 0), Angle(degrees=0))]


def test_part_aligner_align_no_op():
    # tests the case where the part is already at the target pose. It should move and measure once and return.
    host, aligner = make_aligner()

    host.snapshots = [VisionImage.create(1, 1, camera_pose=camera_pose)]
    host.detect_results = [
        PartDetectionResult.create_from_camera_space(
            OBBox2D((0, 0), (5, 10), Angle(degrees=0)),
            camera_pose,
        )
    ]

    result = aligner.align(target_rotation=Angle(degrees=0))

    assert isinstance(result, PartAlignmentResult)
    assert result.delta_position == (0, 0)
    assert result.delta_rotation.degrees == 0
    assert aligner.results == [result]
    assert host.moves == [(Vec2D(0, 0), Angle(degrees=0))]


def test_part_aligner_align_two_step():
    # tests the case where the part reaches the target pose before the number of iterations is exhausted. in this case,
    # the part is aligned to the target pose after the first iteration, so it will do two iterations and exit.
    host, aligner = make_aligner()

    host.snapshots = [VisionImage.create(1, 1, camera_pose=camera_pose)] * 2
    host.detect_results = [
        # First result slightly off center
        PartDetectionResult.create_from_camera_space(
            OBBox2D((1, 2), (5, 10), Angle(degrees=0)),
            camera_pose,
        ),
        # Second result perfectly aligned
        PartDetectionResult.create_from_camera_space(
            OBBox2D((0, 0), (5, 10), Angle(degrees=0)),
            camera_pose,
        ),
    ]

    result = aligner.align(target_rotation=Angle(degrees=0))

    assert isinstance(result, PartAlignmentResult)
    # The final delta position should be (0, 0), as the second iteration will have moved the part to the center.
    assert result.delta_position == (0, 0)
    assert result.delta_rotation.degrees == 0

    # Should have done two iterations.
    assert len(aligner.results) == 2
    assert host.moves == [
        # first move to the initial measurement location.
        (Vec2D(0, 0), Angle(degrees=0)),
        # second move to the adjusted part location and second measurement location.
        (Vec2D(-1, -2), Angle(degrees=0)),
    ]


def test_part_aligner_align_exhaust():
    # tests the case where the iterations are exhausted before the target pose is reached.
    host, aligner = make_aligner()

    host.snapshots = [VisionImage.create(1, 1, camera_pose=camera_pose)] * 3
    host.detect_results = [
        # First result slightly off center
        PartDetectionResult.create_from_camera_space(
            OBBox2D((1, 2), (5, 10), Angle(degrees=0)),
            camera_pose,
        ),
        # Second result still off center
        PartDetectionResult.create_from_camera_space(
            OBBox2D((-3, -4), (5, 10), Angle(degrees=0)),
            camera_pose,
        ),
        # Third result still off center
        PartDetectionResult.create_from_camera_space(
            OBBox2D((5, 6), (5, 10), Angle(degrees=0)),
            camera_pose,
        ),
    ]

    result = aligner.align(target_rotation=Angle(degrees=0))

    assert isinstance(result, PartAlignmentResult)
    # The final delta position should be (-5, -6), as it should contain any remaining displacement from the last
    # measurement, which had the part offset by (5, 6).
    assert result.delta_position == (-5, -6)
    assert result.delta_rotation.degrees == 0

    # Should have done 3 iterations.
    assert len(aligner.results) == 3
    assert host.moves == [
        # first move to the initial measurement location.
        (Vec2D(0, 0), Angle(degrees=0)),
        # second move to the adjusted part location and second measurement location.
        (Vec2D(-1, -2), Angle(degrees=0)),
        # second move to the adjusted part location and third measurement location.
        (Vec2D(2, 2), Angle(degrees=0)),
    ]


def test_part_aligner_align_detection_failure():
    host, aligner = make_aligner()

    host.snapshots = [VisionImage.create(1, 1, camera_pose=camera_pose)]
    host.detect_results = [None]

    result = aligner.align(target_rotation=Angle(degrees=0))

    assert isinstance(result, PartAlignmentFailure)
    assert host.moves == [(Vec2D(0, 0), Angle(degrees=0))]
