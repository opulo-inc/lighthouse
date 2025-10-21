# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""Part alignment.

Part alignment is intended to address pick error by measuring the part's **pose** and adjusting the nozzle's rotation
and position to correct it.

In an ideal world, the nozzle would pick the part up dead center with no rotation every time. In reality, there's
usually some amount of variance in the position and rotation of the part on the nozzle tip. The idea here is to use the
bottom camera to measure the part on the nozzle after picking it up and use that measurement to determine how to
correctly pose the part for placement.

Terminology:

- *Pick error* describes the positional and angular offsets introduced by the nozzle picking the part. Positional error
  is the nozzle's offset from the center of the part, whereas angular error is the difference between the expected
  orientation of the part and its actual orientation.
- A part's *pose* describes its *position* and *orientation*. For the purposes of part alignment, we're almost always
  talking about the pose in *camera space* (see below).
- A *measured pose* describes the pose of a part determined by taking a picture of the part with the bottom camera and
  using part detection algorithms on it.
- The *target pose* describes the desired position and orientation for a part.
- *Camera space* refers to the coordinate system where the origin `(0, 0)` corresponds to the bottom camera's position
  in world space and the exact center of the image space. Units are in `mm` and positive rotation is *counterclockwise*.
  This is the preferred coordinate space for part pose measurement and alignment because working with `(0, 0)` as the
  center makes all of the maths and reasoning a bit easier.
- A *solution* or *motion plan* describes how to move and rotate the nozzle so that the measured pose aligns with the
  target pose. It's composed of a angular displacement *followed by* a linear displacement.
- *Angular displacement* (Δθ, delta_rotation) describes how to rotate the nozzle to align the part's orientation with
  the target pose.
- *Linear displacement* (Δp, delta_position) describes how to move the nozzle to align the part's center with the
  target pose.
- *Run-out* refers to the nozzle's tendency to orbit around the nozzle position instead of rotating in place.

Future work:

- The nozzle likely moves in an ellipse instead of strictly in a circle. It may be a good idea to try to characterize,
  model, and account for this.
- Fancier part detection could give give absolute orientation information which would allow absolute alignment instead
  of relative alignment.
- More sophisticated illumination techniques, such as backlighting, can lead to *far* better detection results and
  faster alignment, it may be worth exploring.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import cached_property, reduce
from typing import Protocol, override

from loglady import Logger

from glimmer.common import canvas2d, colormaps, format_units, logging
from glimmer.common.geometry import Angle, AngleOrDegrees, Matrix3, OBBox2, Vec2, Vec2Like
from glimmer.vision import Annotation, Annotator, Checkpoint, ImageGridChart, VisionImage

from .vision.part_detection import PartDetectionFn, PartDetectionResult


class IRobot(Protocol):
    def position(self) -> Vec2:
        """The nozzle position in **camera space**"""
        ...

    def move(self, xy: Vec2) -> None:
        """Move the nozzle to the given **camera space** x, y."""
        ...

    def rotation(self) -> Angle:
        """The nozzle rotation, counter-clockwise in **camera space**."""
        ...

    def rotate(self, angle: Angle) -> None:
        """Rotate the nozzle counter-clockwise in camera space."""
        ...

    def capture_image(self) -> VisionImage: ...


@dataclass(kw_only=True)
class PartAligner:
    """Part aligner attempts to pose a part as close as possible to the target pose by:

    1. Moving the part over the bottom camera.
    2. Pre-rotating the part to undo any rotation in tape.
    3. Iteratively:
        1. Taking an image of the part.
        2. Measuring the part's pose.
        3. Calculating a motion plan to correct for the difference between the measured and target pose.
        4. Rotating and moving the nozzle to apply corrections.

    It stops either when it has exhausted all iterations or when the part's pose is within a given tolerance. It is
    *very* similar to `VisualSeeker`.

    NOTE: All positions are in bottom **camera** space, relative to the camera center.
    NOTE: All rotations are *counter-clockwise* in **camera**/**world** space. This matches KiCAD and the machine.
    """

    IRobot = IRobot

    robot: IRobot
    detector: PartDetectionFn
    """Should typically be an instance of `PartDetector`."""

    _log: Logger = field(default_factory=lambda: logging.bind(prefix="part-aligner"), init=False, repr=False)

    def align(
        self,
        target_rotation: AngleOrDegrees = 0,
        *,
        initial_rotation: AngleOrDegrees = 0,
        iterations: int = 3,
        angular_tolerance: AngleOrDegrees = 0.2,
        linear_tolerance: float = 0.05,
    ) -> PartAlignmentResult:
        """Iteratively align the part.

        Args:
            target_rotation: The target rotation of the part, counter-clockwise in camera space.
            initial_rotation: Any initial rotation that needs to be undone to get the part to 0° rotation, for example,
                if the part is rotated 90° in its tape, pass 90° here to have that undone before attempting to align
                to target rotation.
            iterations: The maximum number of measure and adjust iterations to perform. Generally this converges on a
                solution within 3 steps. For well calibrated motion systems, convergence can happen in 1 or 2 steps.
            angular_tolerance: If the part is within this amount of rotation from the target rotation, it is considered
                rotationally aligned. This is to accommodate physical limitations and prevent oscillating between
                over/undershooting rotational alignment. Rotational resolution is limited both by the stepper motors
                and the vision system. Stepper motors are typically 1.8° per step with some degree of microstepping,
                and our camera resolution is typically somewhere between 20-50 pixels/mm. The default of 0.2° was chosen
                based on testing against reference datasets and is close to the rotational resolution possible with a
                1.8° stepper motor with 64 microsteps (0.028125°/step)
            linear_tolerance: If a part is within this amount of distance from the target position, it is considered
                aligned. Similar to `angular_tolerance`, the linear resolution is limited by the mechanical and vision
                systems, so this serves a similar purpose to avoid unnecessary iterations when we can't get any closer
                to a perfect solution. The default of 50 μm was chosen based on testing against our reference dataset
                with on our cameras giving between 20-50 pixels/mm (or 50-20 μm/px) of resolution. Better tolerance
                would require subpixel alignment approaches.
        """

        step_results: list[PartAlignmentStepResult] = []

        target_rotation = Angle(degrees=target_rotation)
        initial_rotation = Angle(degrees=initial_rotation)
        angular_tolerance = Angle(degrees=angular_tolerance)

        nozzle_position = Vec2(0, 0)
        nozzle_rotation = -initial_rotation + target_rotation

        self._log.info(f"starting alignment {target_rotation=::sh}, {initial_rotation=::sh}")

        for n in range(iterations):
            self._log.info(f"aligning (iteration {n + 1}/{iterations})")

            self._log.debug(f"measuring at {nozzle_position::s} mm {nozzle_rotation::sh}")

            step_result = self.align_once(
                target_rotation=target_rotation,
                nozzle_position=nozzle_position,
                nozzle_rotation=nozzle_rotation,
            )
            step_results.append(step_result)

            self._log.debug(f"step complete: {step_result.label()}")

            if step_result.is_below_tolerance(linear_tolerance=linear_tolerance, angular_tolerance=angular_tolerance):
                self._log.success(
                    f"remaining motion lower than tolerance of {format_units.mm(linear_tolerance)}, {angular_tolerance:0.3z:sh}"
                )
                break

            nozzle_position = step_result.next_nozzle_position
            nozzle_rotation = step_result.next_nozzle_rotation

        else:
            self._log.info(f"alignment exhausted after {iterations} iterations")

        result = PartAlignmentResult(
            steps=step_results,
            target_rotation=target_rotation,
            angular_tolerance=angular_tolerance,
            linear_tolerance=linear_tolerance,
        )

        self._log.success(f"alignment complete: {result.label()}")
        return result

    def align_once(
        self,
        *,
        target_rotation: AngleOrDegrees,
        nozzle_position: Vec2Like,  # NOTE: camera space!
        nozzle_rotation: AngleOrDegrees,
    ) -> PartAlignmentStepResult:
        """Perform a single alignment and measurement step."""

        target_rotation = Angle(degrees=target_rotation)
        nozzle_rotation = Angle(degrees=nozzle_rotation)
        nozzle_position = Vec2(nozzle_position)

        # Move the nozzle, take a picture.
        self.robot.move(nozzle_position)
        self.robot.rotate(nozzle_rotation)
        image = self.robot.capture_image()

        # Detect the part and get its pose
        detected = self.detector(image)

        # Figure out a motion plan to align the pose
        step_result = solve_alignment(
            detected=detected,
            target_rotation=target_rotation,
            nozzle_position=nozzle_position,
            nozzle_rotation=nozzle_rotation,
        )

        return step_result


@dataclass(kw_only=True, frozen=True)
class PartAlignmentResult:
    steps: list[PartAlignmentStepResult]
    target_rotation: Angle
    angular_tolerance: AngleOrDegrees
    linear_tolerance: float

    def label(self) -> str:
        return (
            f"iterations={len(self.steps)}, "
            f"target_rotation={self.target_rotation::sh}, "
            f"linear_tolerance={format_units.mm(self.linear_tolerance)}, "
            f"angular_tolerance={self.angular_tolerance:0.3z:sh}, "
            f"measured_size={self.measured_size::sh}, "
            f"measured_rotation={self.measured_rotation::sh}, "
            f"total_linear_motion={self.total_linear_motion::sh}, "
            f"total_rotational_motion={self.total_rotational_motion::sh}, "
            f"remaining_linear_motion={self.remaining_linear_motion::sh}, "
            f"remaining_rotational_motion={self.remaining_rotational_motion::sh}"
        )

    @property
    def final_step(self) -> PartAlignmentStepResult:
        assert self.steps
        return self.steps[-1]

    @property
    def total_motion(self) -> tuple[Vec2, Angle]:
        return self.total_linear_motion, self.total_rotational_motion

    @cached_property
    def total_linear_motion(self) -> Vec2:
        return reduce(lambda x, y: x + y, (step.delta_position for step in self.steps[:-1]), Vec2(0, 0))

    @cached_property
    def total_rotational_motion(self) -> Angle:
        return reduce(lambda x, y: x + y, (step.delta_rotation for step in self.steps[:-1]), Angle(degrees=0))

    @property
    def remaining_motion(self) -> tuple[Vec2, Angle]:
        return self.remaining_linear_motion, self.remaining_rotational_motion

    @cached_property
    def remaining_linear_motion(self) -> Vec2:
        if len(self.steps) == 0:
            return Vec2(0, 0)
        return self.final_step.delta_position

    @cached_property
    def remaining_rotational_motion(self) -> Angle:
        if len(self.steps) == 0:
            return Angle(degrees=0)
        return self.final_step.delta_rotation

    @cached_property
    def measured_obb(self) -> OBBox2:
        return self.final_step.measured

    @property
    def measured_size(self) -> Vec2:
        return self.measured_obb.size

    @property
    def measured_rotation(self) -> Angle:
        return self.measured_obb.rotation

    @property
    def nozzle_position(self) -> Vec2:
        return self.final_step.nozzle_position

    @property
    def nozzle_rotation(self) -> Angle:
        return self.final_step.nozzle_rotation

    @property
    def annotated_image(self) -> Annotation:
        return self.final_step.annotated_image

    @property
    def images(self) -> list[VisionImage]:
        return [step.image for step in self.steps]

    @property
    def original_images(self) -> list[Checkpoint]:
        return [step.original_image for step in self.steps]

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

    @override
    def __repr__(self):
        return self.label()


@dataclass(kw_only=True, frozen=True)
class PartAlignmentStepResult:
    image: VisionImage
    detected: PartDetectionResult

    target_position: Vec2  # in camera space, always (0, 0) (camera center). included for completeness.
    target_rotation: Angle  # in camera space

    nozzle_position: Vec2  # in camera space
    nozzle_rotation: Angle  # in camera space

    delta_position: Vec2  # in camera space
    delta_rotation: Angle  # in camera space
    axis_of_rotation: Vec2  # in camera space
    post_rotation_position: Vec2  # in camera space

    next_nozzle_position: Vec2  # in camera space
    next_nozzle_rotation: Angle  # in camera space

    def __post_init__(self):
        self.image.timeline.add(annotation=self._create_result_annotation, key="result", label=self.label())

    def label(self) -> str:
        return f"measured={self.measured::sh}, target={self.target_rotation::sh}, {self.label_motion()})"

    def label_motion(self) -> str:
        return f"Δp={self.delta_position::sh} Δθ={self.delta_rotation::sh}"

    def is_below_tolerance(self, linear_tolerance: float, angular_tolerance: AngleOrDegrees) -> bool:
        angular_tolerance = Angle(degrees=angular_tolerance).degrees

        return (
            abs(self.delta_rotation.degrees) < angular_tolerance and self.delta_position.magnitude() < linear_tolerance
        )

    @property
    def original_image(self) -> Checkpoint:
        return self.image.timeline.start()

    @property
    def measured(self) -> OBBox2:
        """The part bounding box in camera space before any movement, same as `detected.obb.camera`."""
        return self.detected.obb.camera

    obb_0 = measured

    @cached_property
    def obb_1(self) -> OBBox2:
        """The part bounding box after rotating to correct angular displacement."""
        m_dt_e = Matrix3.create_rotation(self.delta_rotation, self.axis_of_rotation)
        return self.obb_0.transform(m_dt_e)

    @cached_property
    def obb_2(self) -> OBBox2:
        """The part bounding box after rotating to correct angular displacement and translating to correct linear
        displacement."""
        m_dp = Matrix3.create_translation(self.delta_position)
        return self.obb_1.transform(m_dp)

    @cached_property
    def rotational_motion_info(self) -> tuple[Vec2, Angle, Angle, float]:
        e = self.axis_of_rotation
        obb_0 = self.obb_0
        obb_1 = self.obb_1
        p_0 = obb_0.center - e
        p_1 = obb_1.center - e
        t_0 = p_0.angle()
        t_1 = p_1.angle()
        r = p_0.magnitude()

        return e, t_0, t_1 - t_0, r

    @cached_property
    def linear_motion_info(self):
        p_1 = self.obb_1.center
        p_2 = self.obb_2.center
        return p_1, p_2

    @cached_property
    def annotated_image(self) -> Annotation:
        return self.image.timeline.get_annotation("result")

    def create_chart(self) -> ImageGridChart:
        self._create_result_annotation()
        return self.image.timeline.create_chart()

    def _make_annotator(self) -> Annotator:
        ann = Annotator(self.image.timeline.start())
        ann.darken(0.5)
        ann.zoom_px(1.5)
        ann.draw_camera_pose()
        return ann

    def _create_result_annotation(self):
        """Annotates this result in a 'standard' view, showing the detected part along with the motion path formed by
        the angular and linear displacement."""

        obb = self.measured
        ann = self._make_annotator()

        # Axis of rotation / nozzle position marker.
        ann.draw_reticle_marker(
            self.axis_of_rotation,
            direction=self.nozzle_rotation,
            radius=0.2,
            space="camera",
            label="nozzle",
        )

        # Target angle marker
        m_theta_t = Matrix3.create_rotation(
            self.target_rotation,
            pivot=obb.center,
        )
        ann.draw_crosshairs(
            *obb.center,
            radius=obb.width,
            space=ann.camera_matrix @ m_theta_t,
            color=ann.next_qualitative_color(),
        )

        # Detected OBB
        ann.draw_rotated_rect_marker(obb, space="camera")

        # Angular displacement marker
        delta_t = self.delta_rotation
        marker_r = max(obb.size) / 2
        ann.draw_rotation_marker(
            obb.center,
            obb.rotation,
            delta_t,
            radius=marker_r * 1,
            inner_radius=marker_r * 0.5,
            draw_extension_lines="start",
            label=f"Δθ={delta_t::sh}",
            space="camera",
        )

        # Motion path markers
        start, end = self.linear_motion_info
        ann.draw_arrow_marker(start, end, space="camera")
        p, start, delta, r = self.rotational_motion_info
        ann.draw_rotation_marker(p, start, delta, radius=r, draw_extension_lines=False, space="camera", color="last")

        return ann

    def create_orbit_annotation(self):
        """Annotates a specialized view showing the estimated axis of rotation and expected part orbit."""
        ann = self._make_annotator()
        e, start, delta, r = self.rotational_motion_info

        # Estimated orbit
        ann.draw_circle(
            *e,
            radius=r,
            space="camera",
            stroke_color="auto",
            thickness=2,
        )
        # Marker showing angular displacement along orbit.
        ann.draw_rotation_marker(
            e,
            start,
            delta,
            radius=r,
            draw_extension_lines=True,
            thickness=5,
            space="camera",
        )
        # Axis of rotation / nozzle position marker.
        ann.draw_reticle_marker(
            e,
            direction=self.nozzle_rotation,
            radius=0.2,
            space="camera",
            label="nozzle",
        )

        return ann

    def create_onionskin_annotation(self):
        """Similar to annotate_result, but shows the part's pose at each step of the motion path"""
        ann = self._make_annotator()
        obb_0 = self.obb_0
        obb_1 = self.obb_1
        obb_2 = self.obb_2

        def color_n(n):
            return colormaps.normalized(colormaps.isoluminant_blue_green_orange(), n, 1, 3, reverse=True)

        # Measured OBB
        ann.context.global_alpha = 0.8
        ann.draw_rotated_rect_marker(
            obb_0,
            space="camera",
            color=color_n(1),
            reticle=False,
        )

        # OBB after angular displacement
        ann.context.global_alpha = 0.9
        p, start, delta, r = self.rotational_motion_info
        ann.draw_rotation_marker(
            p,
            start,
            delta,
            radius=r,
            draw_extension_lines=False,
            space="camera",
            color=color_n(2),
        )
        ann.draw_rotated_rect_marker(obb_1, space="camera", color=color_n(2), reticle=False)

        # OBB after angular and linear displacement
        ann.context.global_alpha = 1
        ann.draw_arrow_marker(
            obb_1.center,
            obb_2.center,
            space="camera",
            color=color_n(3),
        )
        ann.draw_rotated_rect_marker(
            obb_2,
            space="camera",
            color=color_n(3),
            reticle=False,
        )

        return ann


def solve_alignment(
    detected: PartDetectionResult,
    target_rotation: Angle,
    nozzle_position: Vec2,
    nozzle_rotation: Angle,
) -> PartAlignmentStepResult:
    """Given a measured **pose** determine the motion (translation and rotation) needed to align it with a **target**
    pose."""

    # NOTE: pₜ = (0, 0), since the goal is to position the part in the dead center of camera space.
    target_position = Vec2(0, 0)

    measured = detected.obb.camera

    #
    # Stage 1: Estimate angular displacement (Δθ) needed to correctly orient the part.
    #
    # This is tricky because we usually can't determine a part's *absolute* orientation because there just isn't
    # enough information in the image alone. However, we can assume that the parts were picked out of their tape
    # relatively close to their nominal orientation with some small amount of angular error. This means we shouldn't
    # have to do a "full" angular alignment, we can instead align within ±45°.
    #
    # In this approach, Δθ gives the shortest angular distance from the measured orientation (θ₀) to any 90°
    # multiple of the target orientation (θₜ). The easiest way to visualize this is to think of the case of θₜ = 0°,
    # where Δθ will be the shortest angular distance to 0, 90, 180, or 270°. When θₜ ≠ 0°, it essentially rotates the
    # reference frame, for example if θₜ = 45 then Δθ will be the shortest angular distance to 45, 135, 225, or 315°.

    # Δθ = angular distance to closest 90° multiple of θₜ from θ₀
    theta_0 = measured.rotation
    delta_theta = theta_0.distance(target_rotation).normalize_45()

    #
    # Stage 2: Estimate remaining linear displacement (Δp) needed to correctly position the part.
    #
    # Since the part was likely picked with some amount of positional error, we need to determine how much to move the
    # part to position it at its center. A naive approach would be to directly use the detected part's position relative
    # to the camera center, however, that doesn't account for the true kinematics at play. When the nozzle rotates by
    # Δθ to orient the part, the part's center will also move as it will orbit around the nozzle tip- imagine a big
    # part being held right at one of its edges. If we used the original measured center in a case like this, the part
    # would not end up centered and would require another iteration to position correctly.
    #
    # This approach approximates these kinematics by rotating the measured part center by Δθ around the nozzle position
    # and using that to calculate the linear displacement. In an ideal world, this would match the kinematics exactly,
    # however, errors introduced by axial run-out, nozzle offset error, noise, and other factors means that the true
    # axis of rotation differs and therefor reduces the accuracy of this estimation. In practice it tends to work well
    # even with a fair amount of runout.

    # The estimated axis of rotation (e) is the nozzle's position in **camera** space.
    axis_of_rotation = nozzle_position

    # Using the axis of rotation (e), angular displacement (Δθ), and measured part center (p₀), we can estimate
    # the post-rotation center position (p₁) via a rotation & translation matrix:
    #
    #   p₁ = p₀ M(e) M(Δθ)
    #
    p_0 = measured.center
    m_e_theta = Matrix3.create_rotation(delta_theta, axis_of_rotation)
    p_1 = m_e_theta @ p_0

    # The estimated remaining linear displacement Δp is the difference between the target position (pₜ) and the
    # post-rotation position (p₁), thus:
    #
    #   Δp = pₜ - p₁
    #
    delta_p = target_position - p_1

    #
    # Stage 3: calculate adjusted nozzle position and rotation and construct the result.
    #
    next_nozzle_position = nozzle_position + delta_p
    next_nozzle_rotation = nozzle_rotation + delta_theta

    result = PartAlignmentStepResult(
        image=detected.image,
        detected=detected,
        target_position=target_position,
        target_rotation=target_rotation,
        nozzle_position=nozzle_position,
        nozzle_rotation=nozzle_rotation,
        delta_position=delta_p,
        delta_rotation=delta_theta,
        axis_of_rotation=axis_of_rotation,
        post_rotation_position=p_1,
        next_nozzle_position=next_nozzle_position,
        next_nozzle_rotation=next_nozzle_rotation,
    )

    return result
