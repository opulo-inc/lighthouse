# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.common.geometry import Angle, Vec2Like

from .part_alignment import PartAlignmentResult
from .part_alignment_simulation import simulate_once
from .vision.part_detection import PartDetectionError, PartDetector

# NOTE: This is far lower than the normal sensitivity because simulator images are intentionally relatively low
# contrast.
DEFAULT_LIGHT_SENSITIVITY = 0.05

SIZE_TOLERANCE = (0.2, 0.2)  # mm
POSITION_TOLERANCE = (0.02, 0.02)  # mm
ROTATION_TOLERANCE = (0.05, 0.5)  # deg
REMAINING_MOTION_TOLERANCE = (0.1, 0.1)  # mm
REMAINING_ROTATION_TOLERANCE = (1, 1)  # deg


def assert_result(
    result: PartAlignmentResult | PartDetectionError,
    *,
    save_as: str | None = None,
    size: float | None = None,
    delta_position: Vec2Like | None = None,
    delta_rotation: float | None = None,
    delta_position_magnitude: float | None = None,
    remaining_linear_motion: Vec2Like | None = None,
    remaining_rotational_motion: float | None = None,
    steps: int | None = None,
):
    if save_as is not None:
        result.save_chart(save_as)

    assert isinstance(result, PartAlignmentResult), "expected a result, not an error"

    if size is not None:
        assert max(result.measured_obb.size) == pytest.approx(
            size,
            *SIZE_TOLERANCE,
        )

    if delta_position is not None:
        assert result.total_linear_motion.is_close(
            delta_position,
            *POSITION_TOLERANCE,
        )

    if delta_position_magnitude is not None:
        assert result.total_linear_motion.magnitude() == pytest.approx(
            delta_position_magnitude,
            *POSITION_TOLERANCE,
        )

    if delta_rotation is not None:
        assert result.total_rotational_motion.degrees == pytest.approx(
            delta_rotation,
            *ROTATION_TOLERANCE,
        )

    if remaining_linear_motion is not None:
        assert result.remaining_linear_motion.is_close(
            remaining_linear_motion,
            *REMAINING_MOTION_TOLERANCE,
        )

    if remaining_rotational_motion is not None:
        assert result.remaining_rotational_motion.degrees == pytest.approx(
            remaining_rotational_motion, *REMAINING_ROTATION_TOLERANCE
        )

    if steps is not None:
        assert len(result.steps) == steps


@pytest.mark.slow
def test_no_op(save_debug_image_name):
    # Tests the case where the part is already perfectly posed.
    result = simulate_once(
        part="SOT-223",
        target_rotation=0,
        detector=PartDetector(
            part_diameter_mm=7,
            light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
        ),
    )

    assert_result(
        result,
        save_as=save_debug_image_name,
        size=7,
        delta_position=(0, 0),
        delta_rotation=0,
        remaining_linear_motion=(0, 0),
        remaining_rotational_motion=0,
        steps=1,
    )


@pytest.mark.slow
def test_no_op_rotated(save_debug_image_name):
    # Tests the case where the part is already perfectly posed, but instead of only checking at 0°, it checks from
    # -360° to +360°.

    for n in range(-360, 360, 20):
        result = simulate_once(
            part="SOT-223",
            target_rotation=n,
            detector=PartDetector(
                part_diameter_mm=7,
                light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
            ),
        )

        assert_result(
            result,
            save_as=save_debug_image_name,
            size=7,
            delta_position=(0, 0),
            delta_rotation=0,
            remaining_linear_motion=(0, 0),
            remaining_rotational_motion=0,
            steps=1,
        )


@pytest.mark.slow
def test_no_op_with_rotation_in_tape(save_debug_image_name):
    # Tests the case where the part is already perfectly posed, but has some initial rotation
    for n in range(-180, 180, 60):
        for m in range(-180, 180, 60):
            result = simulate_once(
                part="SOT-223",
                target_rotation=n,
                rotation_in_tape=m,
                detector=PartDetector(
                    part_diameter_mm=7,
                    light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
                ),
            )

            assert_result(
                result,
                save_as=save_debug_image_name,
                size=7,
                delta_position=(0, 0),
                delta_rotation=0,
                remaining_linear_motion=(0, 0),
                remaining_rotational_motion=0,
                steps=1,
            )


@pytest.mark.slow
def test_angular_error(save_debug_image_name):
    # like `test_solve_alignment_angular_error`, this tests the part having only angular pick error.
    #
    # This case runs through 360° and checks `solve_alignment()` with angular error of -40° and +40°.

    for n in range(0, 360, 20):
        for m in (-40, +40):
            result = simulate_once(
                part="SOT-223",
                pick_rotation=m,
                target_rotation=n,
                detector=PartDetector(
                    part_diameter_mm=7,
                    light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
                ),
            )

            assert_result(
                result,
                size=7,
                save_as=save_debug_image_name,
                delta_position=(0, 0),
                delta_rotation=-m,
            )


@pytest.mark.slow
def test_positional_error(save_debug_image_name):
    # Like `test_solve_alignment_positional_error` with the part having *only* positional error and no angular error.
    #
    # This case runs through 360° and tests positional errors in four different directions.

    for n in range(0, 360, 20):
        for j in (0, 90, 180, 270):
            positional_error = Angle(degrees=j).direction().scale(3)

            result = simulate_once(
                part="SOT-223",
                pick_offset=positional_error,
                target_rotation=n,
                detector=PartDetector(
                    part_diameter_mm=7,
                    light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
                ),
            )

            assert_result(
                result,
                save_as=save_debug_image_name,
                size=7,
                delta_position_magnitude=positional_error.magnitude(),
                delta_rotation=0,
            )


@pytest.mark.slow
def test_combined_error(save_debug_image_name):
    # Like `test_solve_alignment_combined_error` with the part having both positional and angular error.

    for target_rotation in range(0, 360, 20):
        for angular_error in (-25, +25):
            for positional_error in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                result = simulate_once(
                    part="SOT-223",
                    pick_offset=positional_error,
                    pick_rotation=angular_error,
                    target_rotation=target_rotation,
                    detector=PartDetector(
                        part_diameter_mm=7,
                        light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
                    ),
                )

                # It's difficult to check the intermediate results without re-creating much of the internal logic,
                # so we treat this as a black-box and just assert that the final result should be aligned.
                assert_result(
                    result,
                    save_as=save_debug_image_name,
                    size=7,
                    remaining_linear_motion=(0, 0),
                    remaining_rotational_motion=0,
                )


@pytest.mark.slow
def test_runout_error(save_debug_image_name):
    # Tests performance against nozzle runout error with *no* pick error.

    for target_rotation in range(0, 360, 20):
        result = simulate_once(
            part="SOT-223",
            nozzle_runout=((-1, 1, 4), 42),
            target_rotation=target_rotation,
            detector=PartDetector(
                part_diameter_mm=7,
                light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
            ),
        )

        # Treat this as a black-box and just assert that the final result should be aligned.
        assert_result(
            result,
            save_as=save_debug_image_name,
            size=7,
            remaining_linear_motion=(0, 0),
            remaining_rotational_motion=0,
        )


def test_runout_and_pick_error(save_debug_image_name):
    # Tests performance against nozzle runout error and part pick error. This is essentially a combination of
    # `test_runout_error` and `test_combined_error`.
    for target_rotation in range(0, 360, 20):
        for angular_error in (-25, +25):
            for positional_error in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                result = simulate_once(
                    part="SOT-223",
                    pick_offset=positional_error,
                    pick_rotation=angular_error,
                    nozzle_runout=((-0.25, 0.5, 3), 42),
                    target_rotation=target_rotation,
                    detector=PartDetector(
                        part_diameter_mm=7,
                        light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
                    ),
                )

                # Treat this as a black-box and just assert that the final result should be aligned.
                assert_result(
                    result,
                    save_as=save_debug_image_name,
                    size=7,
                    remaining_linear_motion=(0, 0),
                    remaining_rotational_motion=0,
                )


@pytest.mark.slow
@pytest.mark.parametrize(
    ("part", "size", "sensitivity"),
    [
        ("CP_Elec_3x5.3", 3.8, 0.05),
        ("C_0603_1608Metric", 1.6, 0.1),
        ("C_0805_2012Metric", 2.0, 0.1),
        ("C_1206_3216Metric", 3.2, 0.1),
        ("C_1210_3225Metric", 3.2, 0.1),
        ("R_0603_1608Metric", 1.6, 0.1),
        ("R_0805_2012Metric", 2.0, 0.1),
        ("R_1206_3216Metric", 3.2, 0.1),
        ("R_1210_3225Metric", 3.2, 0.1),
        ("L_0603_1608Metric", 1.6, 0.1),
        ("L_0805_2012Metric", 2.0, 0.1),
        ("L_1206_3216Metric", 3.2, 0.1),
        ("L_1210_3225Metric", 3.2, 0.1),
        ("D_0805_2012Metric", 2.0, 0.1),
        ("D_1206_3216Metric", 3.2, 0.1),
        ("D_SMA", 5.0, 0.1),
        ("D_SMB", 5.3, 0.1),
        ("D_SMC", 8.0, 0.1),
        ("LED_0603_1608Metric", 1.6, 0.3),
        ("LED_0805_2012Metric", 2.0, 0.3),
        ("LED_1206_3216Metric", 3.2, 0.3),
        ("LED_1210_3225Metric", 3.2, 0.3),
        ("LED_RGB_1210", 3.2, 0.1),
        ("LED_RGB_5050-6", 5.4, 0.1),
        ("LFPAK33", 3.3, 0.1),
        ("LFPAK56", 5.6, 0.1),
        ("LQFP-32_5x5mm_P0.5mm", 7.0, 0.1),
        ("LQFP-48_7x7mm_P0.5mm", 9.0, 0.1),
        ("SOT-223", 7.0, 0.1),
        ("SOT-23", 3.0, 0.05),
        ("SOT-23-5", 3.0, 0.05),
        ("SOT-23-6", 3.0, 0.05),
        ("SOT-23-8", 3.0, 0.05),
        ("SSOP-8_3.9x5.05mm_P1.27mm", 6.35, 0.05),
        ("TQFP-32_7x7mm_P0.8mm", 9.0, 0.1),
        ("TSSOP-16_4.4x5mm_P0.65mm", 6.4, 0.05),
        ("Crystal_SMD_0603-2Pin_6.0x3.5mm", 6.0, 0.1),
        ("Crystal_SMD_0603-4Pin_6.0x3.5mm", 6.0, 0.1),
    ],
)
def test_against_different_parts(part: str, size: float, sensitivity: float, save_debug_images):
    # Tests various simulated parts with a set amount of errors.
    positional_error = (0.3, -0.1)
    target_rotation = 45
    rotation_in_tape = 15
    angular_error = 11.5
    nozzle_runout = ((-0.25, 0.1, 0.1), 42)

    result = simulate_once(
        part=part,
        pick_offset=positional_error,
        pick_rotation=angular_error,
        nozzle_runout=nozzle_runout,
        target_rotation=target_rotation,
        rotation_in_tape=rotation_in_tape,
        detector=PartDetector(
            part_diameter_mm=size,
            light_sensitivity=sensitivity,
        ),
    )

    # Treat this as a black-box and just assert that the final result should be aligned.
    assert_result(
        result,
        save_as=f"{part}.png" if save_debug_images else None,
        size=size,
        remaining_linear_motion=(0, 0),
        remaining_rotational_motion=0,
    )
