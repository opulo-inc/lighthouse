# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.common.geometry import Angle, Vec2Like

from .part_alignment import PartAlignmentResult
from .part_alignment_simulation import simulate_once
from .vision.part_detection import PartDetector

# NOTE: This is far lower than the normal sensitivity because simulator images are intentionally relatively low
# contrast.
DEFAULT_LIGHT_SENSITIVITY = 0.05


def assert_result_motion(
    result: PartAlignmentResult,
    delta_position: Vec2Like | None = None,
    delta_rotation: float = 0,
    delta_position_magnitude: float | None = None,
):
    if delta_position is not None:
        assert result.delta_position.is_close(delta_position, rel=1e-1, abs=1e-1)

    if delta_position_magnitude is not None:
        assert result.delta_position.magnitude() == pytest.approx(delta_position_magnitude, rel=1e-1, abs=1e-1)

    assert result.delta_rotation.degrees == pytest.approx(delta_rotation, rel=1e-1, abs=1)


def assert_result_size(result: PartAlignmentResult, size: float):
    assert max(result.measured.size) == pytest.approx(size, 2e-1)


@pytest.mark.slow
def test_no_op(save_debug_image_name):
    # Tests the case where the part is already perfectly posed.
    aligner = simulate_once(
        part="SOT-223",
        target_rotation=0,
        detector=PartDetector(
            part_diameter_mm=7,
            light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
        ),
        save_as=save_debug_image_name,
    )

    assert_result_size(aligner.result, 7)
    assert_result_motion(aligner.result, (0, 0), 0)


@pytest.mark.slow
def test_no_op_rotated(save_debug_image_name):
    # Tests the case where the part is already perfectly posed, but instead of only checking at 0°, it checks from
    # -360° to +360°.

    for n in range(-360, 360, 10):
        aligner = simulate_once(
            part="SOT-223",
            target_rotation=n,
            detector=PartDetector(
                part_diameter_mm=7,
                light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
            ),
            save_as=save_debug_image_name,
        )

        assert_result_size(aligner.result, 7)
        assert_result_motion(aligner.result, (0, 0), 0)


@pytest.mark.slow
def test_angular_error(save_debug_image_name):
    # like `test_solve_alignment_angular_error`, this tests the part having only angular pick error.
    #
    # This case runs through 360° and checks `solve_alignment()` with angular error of -40° and +40°.

    for n in range(0, 360, 10):
        for m in (-40, +40):
            aligner = simulate_once(
                part="SOT-223",
                pick_rotation=m,
                target_rotation=n,
                detector=PartDetector(
                    part_diameter_mm=7,
                    light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
                ),
                save_as=save_debug_image_name,
            )

            # First result should rotate.
            assert_result_motion(aligner.results[0], (0, 0), -m)
            # Second result should be aligned.
            assert_result_motion(aligner.results[1], (0, 0), 0)
            # Final result should be the right size
            assert_result_size(aligner.result, 7)


@pytest.mark.slow
def test_positional_error(save_debug_image_name):
    # Like `test_solve_alignment_positional_error` with the part having *only* positional error and no angular error.
    #
    # This case runs through 360° and tests positional errors in four different directions.

    for n in range(0, 360, 20):
        for j in (0, 90, 180, 270):
            positional_error = Angle(degrees=j).direction().scale(3)

            aligner = simulate_once(
                part="SOT-223",
                pick_offset=positional_error,
                target_rotation=n,
                detector=PartDetector(
                    part_diameter_mm=7,
                    light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
                ),
                save_as=save_debug_image_name,
            )

            # First result should translate.
            assert_result_motion(aligner.results[0], None, 0, positional_error.magnitude())
            # Second result should be aligned.
            assert_result_motion(aligner.results[1], (0, 0), 0)
            # Final result should be the right size
            assert_result_size(aligner.result, 7)


@pytest.mark.slow
def test_combined_error(save_debug_image_name):
    # Like `test_solve_alignment_combined_error` with the part having both positional and angular error.

    for target_rotation in range(0, 360, 20):
        for angular_error in (-25, +25):
            for positional_error in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                aligner = simulate_once(
                    part="SOT-223",
                    pick_offset=positional_error,
                    pick_rotation=angular_error,
                    target_rotation=target_rotation,
                    detector=PartDetector(
                        part_diameter_mm=7,
                        light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
                    ),
                    save_as=save_debug_image_name,
                )

                # It's difficult to check the intermediate results without re-creating much of the internal logic,
                # so we treat this as a black-box and just assert that the final result should be aligned.
                assert_result_motion(aligner.result, (0, 0), 0)
                assert_result_size(aligner.result, 7)


@pytest.mark.slow
def test_runout_error(save_debug_image_name):
    # Tests performance against nozzle runout error with *no* pick error.

    for target_rotation in range(0, 360, 20):
        aligner = simulate_once(
            part="SOT-223",
            nozzle_runout=((-1, 1, 4), 42),
            target_rotation=target_rotation,
            detector=PartDetector(
                part_diameter_mm=7,
                light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
            ),
            save_as=save_debug_image_name,
        )

        # Treat this as a black-box and just assert that the final result should be aligned.
        assert_result_motion(aligner.result, (0, 0), 0)  # Final result should be the right size
        assert_result_size(aligner.result, 7)


def test_runout_and_pick_error(save_debug_image_name):
    # Tests performance against nozzle runout error and part pick error. This is essentially a combination of
    # `test_runout_error` and `test_combined_error`.
    for target_rotation in range(0, 360, 20):
        for angular_error in (-25, +25):
            for positional_error in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                aligner = simulate_once(
                    part="SOT-223",
                    pick_offset=positional_error,
                    pick_rotation=angular_error,
                    nozzle_runout=((-0.25, 0.5, 3), 42),
                    target_rotation=target_rotation,
                    detector=PartDetector(
                        part_diameter_mm=7,
                        light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
                    ),
                    save_as=save_debug_image_name,
                )

                # Treat this as a black-box and just assert that the final result should be aligned.
                assert_result_motion(aligner.result, (0, 0), 0)  # Final result should be the right size
                assert_result_size(aligner.result, 7)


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
    angular_error = 11.5
    nozzle_runout = ((-0.25, 0.1, 0.1), 42)

    aligner = simulate_once(
        part=part,
        pick_offset=positional_error,
        pick_rotation=angular_error,
        nozzle_runout=nozzle_runout,
        target_rotation=target_rotation,
        detector=PartDetector(
            part_diameter_mm=size,
            light_sensitivity=sensitivity,
        ),
        save_as=f"{part}.png" if save_debug_images else None,
    )

    # Treat this as a black-box and just assert that the final result should be aligned.
    assert_result_motion(aligner.result, (0, 0), 0)  # Final result should be the right size
    assert_result_size(aligner.result, size)
