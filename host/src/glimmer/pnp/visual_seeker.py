# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from functools import cached_property, reduce
from pathlib import Path
from typing import Protocol

from loglady import Logger

from glimmer.common import canvas2d, format_units, logging
from glimmer.common.geometry import Vec2, Vec2Like
from glimmer.pnp.errors import DetectionError, PickAndPlaceError
from glimmer.vision.image import VisionImage
from glimmer.vision.image_grid_chart import ImageGridChart
from glimmer.vision.timeline import Annotation, Checkpoint


@dataclass(kw_only=True)
class VisualSeeker:
    """Visual seeker attempts to move the machine as close as possible to a target by iteratively:

    1. Moving to the target's expected position.
    2. Taking a measurement of the visual offset to the target.
    3. Adjusting the expected position based on the measurement.

    Visual seeker returns either when it has exhausted all iterations or when it is within a certain tolerance of the
    target. It can also compensate for discrepancies between the measured offset and real offset using
    `MotionCompensation`.
    """

    # TODO: Consider consolidating these function types into a single Robot protocol.
    move_fn: MoveFn
    capture_image_fn: CaptureImageFn
    measure_fn: MeasureFn

    _motion_comp: MotionCompensation = field(default_factory=lambda: MotionCompensation(), init=False)  # noqa: PLW0108 - lambda to avoid circular reference
    _log: Logger = field(default_factory=lambda: logging.bind(prefix="visual-seeker"), init=False, repr=False)

    def seek(
        self,
        *,
        starting_position: Vec2Like,
        iterations: int = 5,
        tolerance=0.0025,
        apply_motion_compensation: bool = True,
    ) -> VisualSeekResult:
        """Iteratively seek to the target."""

        step_results = []

        starting_position = Vec2(starting_position)

        self._log.info("starting visual seek", starting_position=starting_position)

        self._motion_comp.reset()
        measure_position = starting_position

        for n in range(iterations):
            self._log.info(f"seeking (iteration {n + 1}/{iterations})")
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

            step_results.append(result)

            self._log.debug(f"step complete. {result.label()}")

            if result.is_below_tolerance(tolerance):
                self._log.success(
                    f"remaining distance {format_units.mm(result.offset.magnitude())} is lower than tolerance of {format_units.mm(tolerance)}",
                )
                break

            measure_position = result.next_position

        else:
            self._log.info(f"seeking exhausted after {iterations} iterations")

        result = VisualSeekResult(starting_position=starting_position, steps=step_results)

        self._log.success(f"seeking completed. {result.label()}")
        return result

    def seek_once(
        self,
        position: Vec2Like,
        *,
        starting_position: Vec2 | None = None,
        apply_motion_compensation: bool = False,
    ) -> VisualSeekStepResult:
        position = Vec2(position)

        if starting_position is None:
            starting_position = position

        # Move machine, take picture
        self.move_fn(*position)
        image = self.capture_image_fn()

        offset = self.measure_fn(image)

        if apply_motion_compensation:
            compensation = self._motion_comp.apply(
                measurement_position=position,
                measured_offset=offset,
            )
            offset = compensation.adjusted_offset
        else:
            compensation = None

        result = VisualSeekStepResult(
            image=image,
            position=position,
            offset=offset,
            motion_compensation=compensation,
        )

        return result


class MoveFn(Protocol):
    def __call__(self, x: float, y: float) -> None: ...


class CaptureImageFn(Protocol):
    def __call__(self) -> VisionImage: ...


class MeasureFn(Protocol):
    def __call__(self, image: VisionImage) -> Vec2: ...


@dataclass(kw_only=True, frozen=True)
class VisualSeekResult:
    steps: list[VisualSeekStepResult]
    starting_position: Vec2

    def label(self) -> str:
        return (
            f"iterations={len(self.steps)}, "
            f"final_position={self.final_position::sh}, "
            f"total_motion={self.total_motion::sh}, "
            f"remaining_motion={self.remaining_motion::sh}, "
        )

    @cached_property
    def final_position(self) -> Vec2:
        if len(self.steps) == 0:
            return self.starting_position
        return self.steps[-1].position

    @cached_property
    def total_motion(self) -> Vec2:
        return reduce(lambda x, y: x + y, (step.offset for step in self.steps[:-1]), Vec2())

    @cached_property
    def remaining_motion(self) -> Vec2:
        if len(self.steps) == 0:
            return Vec2()
        return self.steps[-1].offset

    @property
    def images(self) -> list[VisionImage]:
        return [step.image for step in self.steps]

    @property
    def original_images(self) -> list[Checkpoint]:
        return [step.original_image for step in self.steps]

    @property
    def annotated_image(self) -> Annotation:
        assert self.steps
        return self.steps[-1].annotated_image

    def create_chart(self) -> ImageGridChart:
        images = [result.annotated_image for result in self.steps]

        chart = ImageGridChart(
            columns=1,
            rows=len(images),
            cell_size=(1280, 720),
            row_labels=[f"{n + 1}" for n in range(len(images))],
            column_labels=["alignment iterations"],
            cell_have_labels=True,
        )

        for n, img in enumerate(images):
            chart.draw_cell(0, n, image=img, label=img.label)

        chart.draw()

        return chart

    def save_chart(self, path: canvas2d.FSPathLike):
        return self.create_chart().save(path)

    def save_charts(self, path: canvas2d.FSPathLike):
        path = Path(path)
        for n, step in enumerate(self.steps):
            dst = path.with_suffix(f".{n}.jpg")
            step.create_chart().save(dst)


@dataclass(kw_only=True, frozen=True)
class VisualSeekStepResult:
    image: VisionImage

    position: Vec2
    """The position where the measurement was taken, in mm."""

    offset: Vec2
    """The measured offset from the expected position to the measured position, in mm."""

    motion_compensation: MotionCompensationResult | None = None
    """The motion compensation applied, if applicable. This will contain the original, uncompensated offset."""

    def label(self) -> str:
        label = f"position={self.position:0.4z:sh} mm, offset={self.offset:0.4z:sh} mm"

        if self.motion_compensation is not None:
            label = f"{label}, motion_error={self.motion_compensation.motion_error:0.2f}, uncompensated_offset={self.motion_compensation.measured_offset:0.4z:sh} mm"

        return label

    def is_below_tolerance(self, tolerance: float) -> bool:
        return self.offset.magnitude() < tolerance

    @property
    def no_apparent_motion(self) -> bool:
        return self.motion_compensation.no_apparent_motion if self.motion_compensation else False

    @property
    def original_image(self) -> Checkpoint:
        return self.image.timeline.start()

    @property
    def next_position(self) -> Vec2:
        return self.position + self.offset

    @cached_property
    def annotated_image(self) -> Annotation:
        annotation = self.image.timeline.last_annotation()
        assert annotation is not None
        return annotation

    def create_chart(self) -> ImageGridChart:
        return self.image.timeline.create_chart()


@dataclass(kw_only=True)
class MotionCompensation:
    """Motion compensation helps deal with measurement errors introduced by factors such as incorrect pixels/mm or
    lens distortion near the edges of a camera's viewport.

    It works by iteratively comparing the expected motion vs the apparent motion and returning an adjusted position to
    attempt re-measurement.
    """

    max_compensation: float = 0.25

    _measurement_positions: list[Vec2] = field(init=False, default_factory=list)
    _measured_offsets: list[Vec2] = field(init=False, default_factory=list)

    def reset(self):
        self._measurement_positions = []
        self._measured_offsets = []

    def apply(self, measurement_position: Vec2, measured_offset: Vec2) -> MotionCompensationResult:
        self._measurement_positions.append(measurement_position)
        self._measured_offsets.append(measured_offset)

        # Motion compensation can only work after we have at least two measured offsets, so for the first two call we
        # just return the uncompensated motion.
        if len(self._measured_offsets) < 2:
            return MotionCompensationResult(
                measurement_position=measurement_position,
                measured_offset=measured_offset,
                adjusted_offset=measured_offset,
            )

        expected_motion = self._measured_offsets[-2]
        apparent_motion = expected_motion - measured_offset
        no_apparent_motion = False

        try:
            motion_error = expected_motion.magnitude() / apparent_motion.magnitude()
            motion_error = max(1.0 - self.max_compensation, min(1.0 + self.max_compensation, motion_error))

            adjusted_offset = measured_offset.scale(motion_error)

        except ZeroDivisionError:
            # This happens if apparent motion is a zero-length vector, essentially meaning that the machine appeared
            # to not move at all, signaling that we're reached the limit of how much we can compensate.
            adjusted_offset = measured_offset
            motion_error = 0
            no_apparent_motion = True

        return MotionCompensationResult(
            measurement_position=measurement_position,
            measured_offset=measured_offset,
            adjusted_offset=adjusted_offset,
            expected_motion=expected_motion,
            apparent_motion=apparent_motion,
            motion_error=motion_error,
            no_apparent_motion=no_apparent_motion,
        )


@dataclass(kw_only=True, frozen=True, slots=True)
class MotionCompensationResult:
    measurement_position: Vec2
    measured_offset: Vec2
    adjusted_offset: Vec2
    expected_motion: Vec2 = Vec2()
    apparent_motion: Vec2 = Vec2()
    motion_error: float = 1
    no_apparent_motion: bool = False
