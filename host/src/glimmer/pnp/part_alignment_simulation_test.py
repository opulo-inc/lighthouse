# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import itertools

import pytest

from glimmer.common.geometry import Angle, Vec2Like
from glimmer.simulator import SimulatorState

from .part_alignment import PartAlignmentResult
from .part_alignment_simulation import simulate_once
from .vision.part_detection import PartDetector

SAVE_IMAGES = False
# NOTE: This is far lower than the normal sensitivity because simulator images are intentionally relatively low
# contrast.
DEFAULT_LIGHT_SENSITIVITY = 0.05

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
    if delta_position is not None:
        assert result.delta_position.is_close(delta_position, rel=1e-1, abs=1e-1)

    if delta_position_magnitude is not None:
        assert result.delta_position.magnitude() == pytest.approx(delta_position_magnitude, rel=1e-1, abs=1e-1)

    assert result.delta_rotation.degrees == pytest.approx(delta_rotation, rel=1e-1, abs=1)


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

    initial_state = SimulatorState()
    initial_state.left_nozzle.set_part("SOT-223")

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


@pytest.mark.slow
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
