# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import itertools

import pytest

from glimmer.common.geometry import Angle, Vec2Like

from .part_alignment import PartAlignmentResult
from .part_alignment_simulation import simulate_once
from .vision.part_detection import PartDetector

SAVE_IMAGES = False
# NOTE: This is far lower than the normal sensitivity because simulator images are intentionally relatively low
# contrast.
DEFAULT_LIGHT_SENSITIVITY = 0.005

if SAVE_IMAGES:
    _save_as_counter = (f"{n:04n}.png" for n in itertools.count())
else:
    _save_as_counter = (None for _ in itertools.count())


def assert_result_motion(
    result: PartAlignmentResult,
    delta_position: Vec2Like | None = None,
    delta_rotation: float = 0,
    delta_position_magnitude: float | None = None,
):
    try:
        if delta_position is not None:
            assert result.delta_position.is_close(delta_position, rel=1e-1, abs=1e-1)

        if delta_position_magnitude is not None:
            assert result.delta_position.magnitude() == pytest.approx(delta_position_magnitude, rel=1e-1, abs=1e-1)

        assert result.delta_rotation.degrees == pytest.approx(delta_rotation, rel=1e-1, abs=1)
    except AssertionError:
        result.create_annotations().save("failed.png")
        raise


@pytest.mark.slow
def test_no_op():
    # Tests the case where the part is already perfectly posed.
    aligner = simulate_once(
        part="SOT-223",
        target_rotation=0,
        detector=PartDetector(
            part_radius=200,
            light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
        ),
        save_as=next(_save_as_counter),
    )

    assert_result_motion(aligner.result, (0, 0), 0)


@pytest.mark.slow
def test_no_op_rotated():
    # Tests the case where the part is already perfectly posed, but instead of only checking at 0°, it checks from
    # -360° to +360°.

    for n in range(-360, 360, 10):
        aligner = simulate_once(
            part="SOT-223",
            target_rotation=n,
            detector=PartDetector(
                part_radius=200,
                light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
            ),
            save_as=next(_save_as_counter),
        )

        assert_result_motion(aligner.result, (0, 0), 0)


@pytest.mark.slow
def test_angular_error():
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
                    part_radius=200,
                    light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
                ),
                save_as=next(_save_as_counter),
            )

            # First result should rotate.
            assert_result_motion(aligner.results[0], (0, 0), -m)
            # Second result should be aligned.
            assert_result_motion(aligner.results[1], (0, 0), 0)


@pytest.mark.slow
def test_positional_error():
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
                    part_radius=200,
                    light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
                ),
                save_as=next(_save_as_counter),
            )

            # First result should translate.
            assert_result_motion(aligner.results[0], None, 0, positional_error.magnitude())
            # Second result should be aligned.
            assert_result_motion(aligner.results[1], (0, 0), 0)


@pytest.mark.slow
def test_combined_error():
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
                        part_radius=200,
                        light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
                    ),
                    save_as=next(_save_as_counter),
                )

                # It's difficult to check the intermediate results without re-creating much of the internal logic,
                # so we treat this as a black-box and just assert that the final result should be aligned.
                assert_result_motion(aligner.result, (0, 0), 0)


@pytest.mark.slow
def test_runout_error():
    # Tests performance against nozzle runout error with *no* pick error.

    for target_rotation in range(0, 360, 20):
        aligner = simulate_once(
            part="SOT-223",
            nozzle_runout=((-1, 1, 4), 42),
            target_rotation=target_rotation,
            detector=PartDetector(
                part_radius=200,
                light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
            ),
            save_as=next(_save_as_counter),
        )

        # Treat this as a black-box and just assert that the final result should be aligned.
        assert_result_motion(aligner.result, (0, 0), 0)


def test_runout_and_pick_error():
    # Tests performance against nozzle runout error and part pick error. This is essentially a combination of
    # `test_runout_error` and `test_combined_error`.
    for target_rotation in range(0, 360, 20):
        for angular_error in (-25, +25):
            for positional_error in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                aligner = simulate_once(
                    part="SOT-223",
                    pick_offset=positional_error,
                    pick_rotation=angular_error,
                    nozzle_runout=((-1, 1, 4), 42),
                    target_rotation=target_rotation,
                    detector=PartDetector(
                        part_radius=200,
                        light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
                    ),
                    save_as=next(_save_as_counter),
                )

                # Treat this as a black-box and just assert that the final result should be aligned.
                assert_result_motion(aligner.result, (0, 0), 0)


@pytest.mark.slow
@pytest.mark.parametrize(
    "part",
    [
        pytest.param("C_0603_1608Metric", marks=pytest.mark.xfail(reason="insufficient contrast", strict=True)),
        "C_0805_2012Metric",
        "C_1206_3216Metric",
        "C_1210_3225Metric",
        "CP_Elec_3x5.3",
        "Crystal_SMD_0603-2Pin_6.0x3.5mm",
        "Crystal_SMD_0603-4Pin_6.0x3.5mm",
        "R_0603_1608Metric",
        "R_0805_2012Metric",
        "R_1206_3216Metric",
        "R_1210_3225Metric",
        "D_0805_2012Metric",
        "D_1206_3216Metric",
        "D_SMA",
        "D_SMB",
        "D_SMC",
        pytest.param("L_0603_1608Metric", marks=pytest.mark.xfail(reason="insufficient contrast", strict=True)),
        "L_0805_2012Metric",
        "L_1206_3216Metric",
        "L_1210_3225Metric",
        "LED_0603_1608Metric",
        pytest.param("LED_0805_2012Metric", marks=pytest.mark.xfail(reason="insufficient contrast", strict=True)),
        "LED_1206_3216Metric",
        "LED_1210_3225Metric",
        "LED_RGB_1210",
        "LED_RGB_5050-6",
        "LFPAK33",
        "LFPAK56",
        "LQFP-32_5x5mm_P0.5mm",
        "LQFP-48_7x7mm_P0.5mm",
        "QFN-12-1EP_3x3mm_P0.5mm_EP1.65x1.65mm",
        "SOT-223",
        pytest.param("SOT-23", marks=pytest.mark.xfail(reason="insufficient contrast", strict=True)),
        "SOT-23-5",
        "SOT-23-6",
        "SOT-23-8",
        "SSOP-8_3.9x5.05mm_P1.27mm",
        "TQFP-32_7x7mm_P0.8mm",
        "TSSOP-16_4.4x5mm_P0.65mm",
    ],
)
def test_against_different_parts(part):
    # Tests various simulated parts with a set amount of errors.
    positional_error = (1, 0)
    target_rotation = 45
    angular_error = 11.5
    nozzle_runout = ((-1, 1, 4), 42)

    aligner = simulate_once(
        part=part,
        pick_offset=positional_error,
        pick_rotation=angular_error,
        nozzle_runout=nozzle_runout,
        target_rotation=target_rotation,
        detector=PartDetector(
            part_radius=200,
            light_sensitivity=DEFAULT_LIGHT_SENSITIVITY,
        ),
        save_as=f"{part}.png" if SAVE_IMAGES else None,
    )

    # Treat this as a black-box and just assert that the final result should be aligned.
    assert_result_motion(aligner.result, (0, 0), 0)
