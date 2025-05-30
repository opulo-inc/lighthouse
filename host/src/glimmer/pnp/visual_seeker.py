# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, override

from glimmer.common import format_units, logging
from glimmer.common.geometry import Vec2, Vec2Like
from glimmer.pnp.errors import DetectionError, PickAndPlaceError
from glimmer.vision.image import VisionImage
from glimmer.vision.image_grid_chart import ImageGridChart


class VisualSeeker:
    """Visual seeker attempts to move the machine as close as possible to a target by iteratively:

    1. Moving to the target's expected position.
    2. Taking a measurement of the visual offset to the target.
    3. Adjusting the expected position based on the measurement.

    Visual seeker returns either when it has exhausted all iterations or when it is within a certain tolerance of the
    target. It can also compensate for discrepancies between the measured offset and real offset using
    `MotionCompensation`.
    """

    _motion_comp: MotionCompensation

    def __init__(self, *, move_fn: MoveFn, capture_image_fn: CaptureImageFn, measure_fn: MeasureFn):
        super().__init__()
        self.move_fn = move_fn
        self.capture_fn = capture_image_fn
        self.measure_fn = measure_fn
        self.results: list[VisualSeekResult] = []
        self._log = logging.bind(prefix="visual-seeker")
        self._motion_comp = MotionCompensation()

    def seek(
        self,
        *,
        starting_position: Vec2Like,
        iterations: int = 5,
        tolerance=0.01,
        apply_motion_compensation: bool = True,
    ) -> VisualSeekResult:
        """Iteratively seek to the target."""
        starting_position = Vec2(starting_position)

        self._log.info("starting visual seek", starting_position=starting_position)

        self.results = []
        self._motion_comp.reset()
        measure_position = starting_position
        last_result = VisualSeekResult(
            image=VisionImage.create(0, 0),
            measured_offset=Vec2(0, 0),
            measurement_position=starting_position,
            starting_position=starting_position,
        )

        for n in range(1, iterations + 1):
            self._log.info(f"seeking (iteration {n}/{iterations})")
            self._log.debug(f"measuring at {measure_position:0.4z:s} mm")

            try:
                result = self.seek_once(
                    position=measure_position,
                    starting_position=starting_position,
                    apply_motion_compensation=apply_motion_compensation,
                )
            except DetectionError as err:
                self._log.error(f"failed to detect target: {err.message}")
                raise

            except PickAndPlaceError as err:
                self._log.error(f"failed to seek to target: {err.message}")
                raise

            except Exception as err:
                self._log.error("unexpected error while seeking", err=err)
                raise

            last_result = result

            self._log.debug(result.label())

            if result.is_below_tolerance(tolerance):
                self._log.success(
                    f"remaining distance {format_units.mm(result.remaining_distance)} is lower than tolerance of {format_units.mm(tolerance)}",
                )
                break

            measure_position = result.next_measurement_position

        else:
            self._log.info(f"seeking exhausted after {iterations} iterations")

        return last_result

    def seek_once(
        self,
        position: Vec2Like,
        *,
        starting_position: Vec2 | None = None,
        apply_motion_compensation: bool = False,
    ) -> VisualSeekResult:
        position = Vec2(position)

        if starting_position is None:
            starting_position = position

        # Move machine, take picture
        self.move_fn(*position)
        image = self.capture_fn()

        offset = self.measure_fn(image)

        result = VisualSeekResult(
            image=image,
            measurement_position=position,
            measured_offset=offset,
            starting_position=starting_position,
        )

        if apply_motion_compensation:
            compensation = self._motion_comp.apply(
                measurement_position=result.measurement_position,
                measured_offset=result.measured_offset,
            )
            result = MotionCompensatedVisualSeekResult.create(uncompensated=result, compensation=compensation)

        self.results.append(result)

        return result

    def _apply_motion_compensation(
        self,
        motion_comp: MotionCompensation,
        seek_result: VisualSeekResult,
    ) -> VisualSeekResult:
        motion_result = motion_comp.apply(
            measurement_position=seek_result.measurement_position,
            measured_offset=seek_result.measured_offset,
        )
        return MotionCompensatedVisualSeekResult.create(uncompensated=seek_result, compensation=motion_result)


class MoveFn(Protocol):
    def __call__(self, x: float, y: float) -> None: ...


class CaptureImageFn(Protocol):
    def __call__(self) -> VisionImage: ...


class MeasureFn(Protocol):
    def __call__(self, image: VisionImage) -> Vec2: ...


@dataclass(kw_only=True, slots=True)
class VisualSeekResult:
    image: VisionImage
    measurement_position: Vec2
    measured_offset: Vec2
    starting_position: Vec2

    def label(self) -> str:
        return (
            f"measurement position={self.measurement_position:0.4z:sh} mm, "
            f"measured offset={self.measured_offset:0.4z:sh} mm, "
            f"remaining distance={format_units.mm(self.remaining_distance)}"
        )

    def is_below_tolerance(self, tolerance: float) -> bool:
        return self.remaining_distance < tolerance

    @property
    def next_measurement_position(self) -> Vec2:
        return self.measurement_position + self.measured_offset

    @property
    def cumulative_offset(self) -> Vec2:
        return self.next_measurement_position - self.starting_position

    @property
    def remaining_distance(self):
        return self.measured_offset.magnitude()

    def create_timeline_chart(self) -> ImageGridChart:
        return self.image.timeline.create_chart()


@dataclass(kw_only=True)
class MotionCompensatedVisualSeekResult(VisualSeekResult):
    uncompensated: VisualSeekResult
    compensation: MotionCompensationResult

    @classmethod
    def create(
        cls, uncompensated: VisualSeekResult, compensation: MotionCompensationResult
    ) -> MotionCompensatedVisualSeekResult:
        return cls(
            uncompensated=uncompensated,
            compensation=compensation,
            image=uncompensated.image,
            starting_position=uncompensated.starting_position,
            measurement_position=uncompensated.measurement_position,
            measured_offset=compensation.adjusted_offset,
        )

    @override
    def label(self) -> str:
        return (
            f"measurement position={self.measurement_position:0.4z:sh} mm, "
            f"measured offset={self.measured_offset:0.4z:sh} mm, "
            f"remaining distance={format_units.mm(self.remaining_distance)}, "
            f"uncompensated measured offset={self.uncompensated.measured_offset:0.4z:sh} mm, "
            f"motion error={self.compensation.motion_error:0.2f}"
        )

    @override
    def is_below_tolerance(self, tolerance: float) -> bool:
        if self.compensation.no_apparent_motion:
            return True
        return super().is_below_tolerance(tolerance)


class MotionCompensation:
    """Motion compensation helps deal with measurement errors introduced by factors such as incorrect pixels/mm or
    lens distortion near the edges of a camera's viewport.

    It works by iteratively comparing the expected motion vs the apparent motion and returning an adjusted position to
    attempt re-measurement.
    """

    _measurement_positions: list[Vec2]
    _measured_offsets: list[Vec2]

    def __init__(self):
        super().__init__()
        self._measurement_positions = []
        self._measured_offsets = []

    def reset(self):
        self._measurement_positions = []
        self._measured_offsets = []

    def apply(self, measurement_position: Vec2, measured_offset: Vec2) -> MotionCompensationResult:
        self._measurement_positions.append(measurement_position)
        self._measured_offsets.append(measured_offset)

        # Motion compensation can only work after we have at least two measured offsets, so for the first call we just
        # return the uncompensated motion.
        if len(self._measured_offsets) < 2:
            return MotionCompensationResult(
                adjusted_offset=measured_offset,
                expected_motion=Vec2(0, 0),
                apparent_motion=Vec2(0, 0),
            )

        expected_motion = self._measured_offsets[-2]
        apparent_motion = expected_motion - measured_offset

        try:
            motion_error = expected_motion.magnitude() / apparent_motion.magnitude()
        except ZeroDivisionError:
            # This happens if apparent motion is a zero-length vector, essentially meaning that the machine appeared
            # to not move at all, signaling that we're reached the limit of how much we can compensate.
            return MotionCompensationResult(
                adjusted_offset=measured_offset,
                expected_motion=expected_motion,
                apparent_motion=apparent_motion,
                motion_error=0,
                no_apparent_motion=True,
            )

        adjusted_offset = measured_offset.scale(motion_error)

        return MotionCompensationResult(
            adjusted_offset=adjusted_offset,
            expected_motion=expected_motion,
            apparent_motion=apparent_motion,
            motion_error=motion_error,
        )


@dataclass(frozen=True, slots=True)
class MotionCompensationResult:
    adjusted_offset: Vec2
    expected_motion: Vec2
    apparent_motion: Vec2
    motion_error: float = 1
    no_apparent_motion: bool = False
