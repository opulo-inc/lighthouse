# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal

from glimmer.cameraio import SnapshotError
from glimmer.common import format_units, logging
from glimmer.common.geometry import Vec2D

from .errors import MeasurementError, VisualSeekError

type MoveFn = Callable[[float, float], Any]
type MeasureFn = Callable[[], Vec2D]


class VisualSeeker:
    """Visual seeker attempts to move the machine as close as possible to a target by iteratively:

    1. Moving to the target's expected position.
    2. Taking a measurement of the visual offset to the target.
    3. Adjusting the expected position based on the measurement.

    Visual seeker returns either when it has exhausted all iterations or when it is within a certain tolerance of the
    target. It can also compensation for discrepancies between the measured offset and real offset using
    `MotionCompensation`.
    """

    def __init__(self, *, move: MoveFn, measure: MeasureFn):
        super().__init__()
        self.move = move
        self.measure = measure
        self._log = logging.bind(prefix="visual-seeker")

    def seek(
        self,
        *,
        starting_position: Vec2D,
        iterations: int = 5,
        measurement_attempts=3,
        tolerance=0.01,
        use_motion_compensation: bool = True,
    ) -> VisualSeekResult:
        self._log.info("starting visual seek...", starting_position=starting_position)

        motion_comp = MotionCompensation()
        measure_position = starting_position
        measured_offset = Vec2D(0, 0)

        for n in range(1, iterations + 1):
            self._log.info(f"seeking (iteration {n}/{iterations})")

            measured_offset = self.seek_once(measure_position, measurement_attempts=measurement_attempts)

            remaining_distance = measured_offset.magnitude()

            self._log.debug(
                f"measurement {n}", offset=measured_offset, remaining_distance=format_units.mm(remaining_distance)
            )

            if remaining_distance <= tolerance:
                self._log.success(
                    "remaining distance is lower than tolerance, seeking complete",
                    tolerance=format_units.mm(tolerance),
                )
                break

            if not use_motion_compensation:
                measure_position += measured_offset
                continue

            next_position = self._apply_motion_compensation(motion_comp, measure_position, measured_offset)
            if next_position is False:
                break

            measure_position = next_position

        else:
            self._log.info(f"seeking exhausted after {iterations} iterations")

        return VisualSeekResult(
            final_position=measure_position,
            offset_from_start=measure_position - starting_position,
        )

    def _apply_motion_compensation(
        self, motion_comp: MotionCompensation, measure_position: Vec2D, measured_offset: Vec2D
    ) -> Vec2D | Literal[False]:
        result = motion_comp.apply(measure_position=measure_position, measured_offset=measured_offset)

        match result:
            case "no_apparent_motion":
                self._log.debug("apparent motion is too small to seek any closer")
                return False
            case MotionCompensationInitialResult():
                return result.next_measure_position
            case MotionCompensationResult():
                self._log.debug(
                    "applying motion compensation",
                    motion_errorcompensation=result.motion_error,
                    expected_motion=format_units.mm(result.expected_motion.magnitude()),
                    apparent_motion=format_units.mm(result.apparent_motion.magnitude()),
                )
                return result.next_measure_position

    def seek_once(self, position: Vec2D, measurement_attempts: int = 3):
        last_err = None

        for n in range(1, measurement_attempts + 1):
            self._log.debug(f"measuring offset... (attempt {n}/{measurement_attempts})...", position=position)

            self.move(*position)

            try:
                return self.measure()

            except (MeasurementError, SnapshotError) as err:
                self._log.warning("measurement failed", err=err)
                last_err = err

        self._log.error("measurement attempts exhausted")
        raise VisualSeekError() from last_err


@dataclass(frozen=True, slots=True)
class VisualSeekResult:
    final_position: Vec2D
    offset_from_start: Vec2D


class MotionCompensation:
    """Motion compensation helps deal with measurement errors introduced by factors such as incorrect pixels/mm or
    lens distortion near the edges of a camera's viewport.

    It works by iteratively comparing the expected motion vs the apparent motion and returning an adjusted position to
    attempt re-measurement.
    """

    def __init__(self):
        super().__init__()
        self._measure_positions: list[Vec2D] = []
        self._measured_offsets: list[Vec2D] = []

    def apply(
        self, measure_position: Vec2D, measured_offset: Vec2D
    ) -> MotionCompensationInitialResult | MotionCompensationResult | Literal["no_apparent_motion"]:
        self._measure_positions.append(measure_position)
        self._measured_offsets.append(measured_offset)

        # Motion compensation can only work after we have at least two measured offsets, so for the first call we just
        # return the uncompensated motion.
        if len(self._measured_offsets) < 2:
            return MotionCompensationInitialResult(measure_position + measured_offset)

        expected_motion = self._measured_offsets[-2]
        apparent_motion = expected_motion - measured_offset

        try:
            motion_error = expected_motion.magnitude() / apparent_motion.magnitude()
        except ZeroDivisionError:
            # This happens if apparent motion is a zero-length vector, essentially meaning that the machine appeared
            # to not move at all, signaling that we're reached the limit of how much we can compensate.
            return "no_apparent_motion"

        adjusted_offset = measured_offset.scale(motion_error)
        next_measure_position = measure_position + adjusted_offset

        return MotionCompensationResult(
            next_measure_position=next_measure_position,
            expected_motion=expected_motion,
            apparent_motion=apparent_motion,
            motion_error=motion_error,
        )


@dataclass(frozen=True, slots=True)
class MotionCompensationInitialResult:
    next_measure_position: Vec2D


@dataclass(frozen=True, slots=True)
class MotionCompensationResult:
    next_measure_position: Vec2D
    expected_motion: Vec2D
    apparent_motion: Vec2D
    motion_error: float
