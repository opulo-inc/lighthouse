# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from dataclasses import dataclass, field
from typing import override

import pytest

from glimmer.common.geometry import Angle, CameraPose, OBBox2, Vec2
from glimmer.vision.image import VisionImage

from .part_alignment import IRobot, PartAligner, solve_alignment
from .vision.part_detection import PartDetectionError, PartDetectionFn, PartDetectionResult

CAMERA_POSE = CameraPose.create_from_known_properties(image_size=(1, 1), position=(0, 0), pixels_per_mm=10)
IMAGE = VisionImage.create_empty(camera_pose=CAMERA_POSE)


def create_part_detection_result(obb: OBBox2) -> PartDetectionResult:
    detected = PartDetectionResult.create_from_camera_space(image=IMAGE, obb=obb)
    return detected


def test_solve_alignment_idempotent():
    # This tests the constraint that `solve_alignment()` should be idempotent - that is, it should end up with a
    # "no-op" motion plan that has no rotation and translation when the part is already posed correctly.

    for n in range(360):
        target_rotation = Angle(degrees=n)
        detected = create_part_detection_result(OBBox2((0, 0), (5, 10), target_rotation))

        result = solve_alignment(
            detected=detected,
            target_rotation=target_rotation,
            nozzle_position=Vec2(0, 0),
            nozzle_rotation=Angle(degrees=0),
        )

        assert result.delta_position == (0, 0)
        assert result.delta_rotation.degrees == 0


def test_solve_alignment_angular_error():
    # This tests `solve_alignment()` with the part having *only* angular error and no positional error. In this case,
    # the resulting motion plan should only rotate and should rotate exactly `-1 * angular error`.
    #
    # This case runs through 360° and checks `solve_alignment()` with angular error of -40° and +40°, which is right at
    # the edge of what it's designed to handle.

    for n in range(360):
        target_rotation = Angle(degrees=n)
        for j in (-40, +40):
            angular_error = Angle(degrees=j)
            detected = create_part_detection_result(OBBox2((0, 0), (5, 10), target_rotation + angular_error))

            result = solve_alignment(
                detected=detected,
                target_rotation=target_rotation,
                nozzle_position=Vec2(0, 0),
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
        obb = OBBox2((0, 0), (5, 10), target_rotation + angular_error)
        detected = create_part_detection_result(obb)

        result = solve_alignment(
            detected=detected,
            target_rotation=target_rotation,
            nozzle_position=Vec2(0, 0),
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
            detected = create_part_detection_result(OBBox2(positional_error, (5, 10), target_rotation))

            result = solve_alignment(
                detected=detected,
                target_rotation=target_rotation,
                nozzle_position=Vec2(0, 0),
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
    detected = create_part_detection_result(OBBox2((5, 0), (10, 10), target_rotation + Angle(degrees=22.5)))

    result = solve_alignment(
        detected=detected,
        target_rotation=target_rotation,
        nozzle_position=Vec2(0, 0),
        nozzle_rotation=Angle(degrees=0),
    )

    assert result.delta_position.is_close((-4.6, 1.9), 1e-2)
    assert result.delta_rotation.degrees == -22.5


@dataclass(kw_only=True, slots=True)
class RobotStub(IRobot):
    position_: Vec2 = field(default_factory=Vec2.zero)
    rotation_: Angle = field(default_factory=lambda: Angle(degrees=0))
    captures_: list[VisionImage] = field(default_factory=list)
    moves_: list[Vec2 | Angle] = field(default_factory=list, init=False)

    @override
    def move(self, xy: Vec2):
        self.position_ = xy
        self.moves_.append(xy)

    @override
    def position(self):
        return self.position_

    @override
    def rotate(self, angle: Angle):
        self.moves_.append(angle)

    @override
    def rotation(self):
        return self.rotation_

    @override
    def capture_image(self):
        return self.captures_.pop(0)


@dataclass(kw_only=True, slots=True)
class DetectorStub(PartDetectionFn):
    results_: list[PartDetectionResult | Exception] = field(default_factory=list)

    @override
    def __call__(self, image: VisionImage) -> PartDetectionResult:
        result = self.results_.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


def test_part_aligner_align_once_no_op():
    robot = RobotStub(
        captures_=[
            VisionImage.create(1, 1, camera_pose=CAMERA_POSE),
        ],
    )
    detector = DetectorStub(
        results_=[
            create_part_detection_result(OBBox2((0, 0), (5, 10), 0)),
        ]
    )
    aligner = PartAligner(robot=robot, detector=detector)

    step_result = aligner.align_once(
        target_rotation=0,
        nozzle_position=Vec2(0, 0),
        nozzle_rotation=0,
    )

    assert step_result.delta_position == (0, 0)
    assert step_result.delta_rotation.degrees == 0
    assert robot.moves_ == [Vec2(0, 0), Angle(degrees=0)]


def test_part_aligner_align_once_detection_failure():
    robot = RobotStub(captures_=[IMAGE])
    detector = DetectorStub(results_=[PartDetectionError(image=IMAGE)])
    aligner = PartAligner(robot=robot, detector=detector)

    with pytest.raises(PartDetectionError):
        aligner.align_once(
            target_rotation=0,
            nozzle_position=Vec2(0, 0),
            nozzle_rotation=0,
        )

    assert robot.moves_ == [Vec2(0, 0), Angle(degrees=0)]


def test_part_aligner_align_no_op():
    # tests the case where the part is already at the target pose. It should move and measure once and return.
    robot = RobotStub(captures_=[IMAGE])
    detector = DetectorStub(
        results_=[
            create_part_detection_result(OBBox2((0, 0), (5, 10), 0)),
        ]
    )
    aligner = PartAligner(robot=robot, detector=detector)

    result = aligner.align(target_rotation=0)

    assert len(result.steps) == 1
    assert result.total_linear_motion == (0, 0)
    assert result.total_rotational_motion.degrees == 0
    assert robot.moves_ == [Vec2(0, 0), Angle(degrees=0)]


def test_part_aligner_align_no_op_with_picked_rotation():
    # like test_part_aligner_align_no_op, but includes a picked rotation
    robot = RobotStub(captures_=[IMAGE])
    detector = DetectorStub(
        results_=[
            create_part_detection_result(OBBox2((0, 0), (5, 10), 0)),
        ]
    )
    aligner = PartAligner(robot=robot, detector=detector)

    result = aligner.align(target_rotation=0, initial_rotation=45)

    assert len(result.steps) == 1
    assert result.total_linear_motion == (0, 0)
    assert result.total_rotational_motion.degrees == 0
    # Should move -45 to counteract the picked rotation
    assert robot.moves_ == [Vec2(0, 0), Angle(degrees=-45)]


def test_part_aligner_align_two_step():
    # tests the case where the part reaches the target pose before the number of iterations is exhausted. in this case,
    # the part is aligned to the target pose after the first iteration, so it will do two iterations and exit.

    robot = RobotStub(captures_=[IMAGE, IMAGE])
    detector = DetectorStub(
        results_=[
            # First result slightly off center
            create_part_detection_result(OBBox2((1, 2), (5, 10), 0)),
            # Second result perfectly aligned
            create_part_detection_result(OBBox2((0, 0), (5, 10), 0)),
        ]
    )
    aligner = PartAligner(robot=robot, detector=detector)

    result = aligner.align(target_rotation=0)

    # The total linear motion should counteract the slightly off center position returned by the first measurement.
    assert result.total_linear_motion == (-1, -2)
    assert result.total_rotational_motion.degrees == 0

    # Should have done two iterations.
    assert len(result.steps) == 2
    assert robot.moves_ == [
        # first move to the initial measurement location.
        Vec2(0, 0),
        Angle(degrees=0),
        # second move to the adjusted part location and second measurement location.
        Vec2(-1, -2),
        Angle(degrees=0),
    ]


def test_part_aligner_align_exhaust():
    # tests the case where the iterations are exhausted before the target pose is reached.

    robot = RobotStub(captures_=[IMAGE, IMAGE, IMAGE])
    detector = DetectorStub(
        results_=[
            # First result slightly off center
            create_part_detection_result(OBBox2((1, 2), (5, 10), 0)),
            # Second result still off center
            create_part_detection_result(OBBox2((-3, -4), (5, 10), 0)),
            # Third result still off center
            create_part_detection_result(OBBox2((5, 6), (5, 10), 0)),
        ]
    )
    aligner = PartAligner(robot=robot, detector=detector)

    result = aligner.align(target_rotation=0)

    # Should have done 3 iterations.
    assert len(result.steps) == 3
    assert result.steps[0].delta_position == (-1, -2)
    assert result.steps[1].delta_position == (3, 4)
    assert result.steps[2].delta_position == (-5, -6)

    # Check host moves
    assert robot.moves_ == [
        # first move to the initial measurement location.
        Vec2(0, 0),
        Angle(degrees=0),
        # second move to the adjusted part location and second measurement location.
        Vec2(-1, -2),
        Angle(degrees=0),
        # second move to the adjusted part location and third measurement location.
        Vec2(2, 2),
        Angle(degrees=0),
    ]

    # The total linear motion should match the difference between the first and second measurement and also be the
    # same as the last movement made by the machine.
    assert result.total_linear_motion == (2, 2)
    assert result.total_rotational_motion.degrees == 0


def test_part_aligner_align_detection_failure():
    robot = RobotStub(captures_=[IMAGE])
    detector = DetectorStub(results_=[PartDetectionError(image=IMAGE)])
    aligner = PartAligner(robot=robot, detector=detector)

    with pytest.raises(PartDetectionError):
        aligner.align(target_rotation=0)

    assert robot.moves_ == [
        Vec2(0, 0),
        Angle(degrees=0),
    ]
