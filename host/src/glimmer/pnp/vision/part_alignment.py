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

from dataclasses import dataclass
from functools import cached_property
from typing import Literal, Protocol

from glimmer.common import colormaps, logging
from glimmer.common.dataclasses_ext import shallow_asdict
from glimmer.common.geometry import Angle, Matrix3, OBBox2D, Vec2D, Vec2DLike
from glimmer.vision import Annotator, VisionImage
from glimmer.vision.image import VisionImageAnnotation
from glimmer.vision.image_grid_chart import ImageGridChart

from .part_detection import PartDetectionFn, PartDetectionResult

type _AnnotationTypes = Literal["result", "orbit", "onion"]
type AnnotationTypes = _AnnotationTypes | set[_AnnotationTypes] | bool | None


class MoveFn(Protocol):
    def __call__(self, x: float, y: float, z: float, a: float) -> None:
        """Moves and rotates the nozzle in camera space, where:

        - `x` & `y` are relative to the camera's position.
        - `z` is relative to the height where the nozzle is in focus.
        - `a` is rotation counter-clockwise.
        """
        ...


class SnapshotFn(Protocol):
    def __call__(self) -> VisionImage: ...


class PartAligner:
    """Part aligner attempts to pose a part as close as possible to the target pose by iteratively:

    1. Moving the part over the botttom camera.
    2. Taking an image of the part.
    3. Measuring the part's pose.
    4. Calculating a motion plan to correct for the difference between the measured and target pose.
    5. Rotating and moving the nozzle to apply corrections.

    It stops either when it has exhausted all iterations or when the part's pose is within a given tolerance. It is
    *very* similar to `VisualSeeker`.

    NOTE: All positions are in bottom **camera** space, relative to the camera center.
    NOTE: All rotations are *counter-clockwise* in **camera**/**world** space. This matches KiCAD and the machine.
    """

    def __init__(
        self,
        *,
        move_fn: MoveFn,
        snapshot_fn: SnapshotFn,
        detect_fn: PartDetectionFn,
    ):
        """
        Args:
        - `move_fn(xy, a)` should move the nozzle to the given **camera space** x, y, and rotation.
        - `snapshot_fn()` should return a `VisionImage` taken from the bottom camera.
        - `detect_fn(img)` should typically be an instance of `PartDetector`.
        """
        super().__init__()
        self.move_fn = move_fn
        self.snapshot_fn = snapshot_fn
        self.detect_fn = detect_fn
        self.results: list[PartAlignmentResult | PartAlignmentFailure] = []
        self._log = logging.bind(prefix="part-aligner")

    def align(
        self,
        target_rotation: Angle | float = 0,
        *,
        starting_position: Vec2DLike = (0, 0),
        nozzle_z: float = 0,  # NOTE: Relative to camera focal point!
        iterations: int = 3,
        angular_tolerance: Angle | float = 0.1,
        linear_tolerance: float = 0.01,
        create_annotations: AnnotationTypes = False,
    ) -> PartAlignmentFailure | PartAlignmentResult:
        """Iteratively align the part."""
        self.results = []

        starting_position = Vec2D.create(starting_position)

        if not isinstance(target_rotation, Angle):
            target_rotation = Angle(degrees=target_rotation)

        if not isinstance(angular_tolerance, Angle):
            angular_tolerance = Angle(degrees=angular_tolerance)

        self._log.info(f"starting alignment, target={target_rotation::sh}")

        measure_position = starting_position
        nozzle_rotation = target_rotation
        result = None

        for n in range(1, iterations + 1):
            self._log.info(f"aligning iteration {n}/{iterations}")

            self._log.debug(f"measuring at {measure_position::s} mm {nozzle_rotation::sh}")

            result = self.align_once(
                target_rotation=target_rotation,
                nozzle_position=measure_position,
                nozzle_rotation=nozzle_rotation,
                nozzle_z=nozzle_z,
                create_annotations=create_annotations,
            )

            if isinstance(result, PartAlignmentFailure):
                self._log.error("failed to detect part")
                return result

            self._log.debug(f"{result.label()}")

            if result.is_below_tolerance(linear_tolerance=linear_tolerance, angular_tolerance=angular_tolerance):
                self._log.success(
                    f"remaining motion lower than tolerance of {linear_tolerance:0.3f} mm, {angular_tolerance:0.3z:sh}"
                )
                break

            measure_position = result.next_nozzle_position
            nozzle_rotation = result.next_nozzle_rotation

        else:
            self._log.info(f"alignment exhausted after {iterations} iterations")

        assert result is not None
        self._log.success(f"alignment complete, remaining motion: {result.label_motion()}")
        return result

    def align_once(
        self,
        *,
        target_rotation: Angle | float,
        nozzle_position: Vec2DLike,  # NOTE: camera space!
        nozzle_rotation: Angle | float,
        nozzle_z: float = 0,  # NOTE: Relative to camera focal point!
        create_annotations: AnnotationTypes = False,
    ) -> PartAlignmentResult | PartAlignmentFailure:
        """Perform a single alignment and measurement step."""

        if not isinstance(target_rotation, Angle):
            target_rotation = Angle(degrees=target_rotation)

        if not isinstance(nozzle_rotation, Angle):
            nozzle_rotation = Angle(degrees=nozzle_rotation)

        nozzle_position = Vec2D.create(nozzle_position)

        # Move the nozzle, take a picture.
        self.move_fn(nozzle_position.x, nozzle_position.y, nozzle_z, nozzle_rotation.degrees)
        snapshot = self.snapshot_fn()

        # Detect the part and get its pose
        detected = self.detect_fn(snapshot)

        if detected is None:
            result = PartAlignmentFailure(snapshot=snapshot)
            self.results.append(result)
            return result

        # Figure out a motion plan to align the pose
        solution = solve_alignment(
            detected=detected,
            target_rotation=target_rotation,
            nozzle_position=nozzle_position,
            nozzle_rotation=nozzle_rotation,
        )
        result = PartAlignmentResult.create(snapshot=snapshot, solution=solution)
        result.annotate(create_annotations)
        self.results.append(result)

        return result

    @property
    def result(self) -> PartAlignmentResult | PartAlignmentFailure | None:
        if not self.results:
            return None
        return self.results[-1]

    def chart_results(self) -> ImageGridChart:
        snapshots = (result.snapshot for result in self.results)
        images = [snapshot.last_annotation or snapshot.last_checkpoint for snapshot in snapshots]

        chart = ImageGridChart(
            columns=1,
            rows=len(images),
            cell_size=(1280, 720),
            row_labels=[f"{n}" for n in range(len(images))],
            cell_have_labels=True,
        )

        for n, img in enumerate(images):
            chart.draw_cell(0, n, image=img, label=img.label if isinstance(img, VisionImageAnnotation) else None)

        chart.draw()

        return chart


def solve_alignment(
    detected: PartDetectionResult,
    target_rotation: Angle,
    nozzle_position: Vec2D,
    nozzle_rotation: Angle,
) -> PartAlignmentSolution:
    """Given a measured **pose** determine the motion (translation and rotation) needed to align it with a **target**
    pose."""

    # NOTE: pₜ = (0, 0), since the goal is to position the part in the dead center of camera space.
    target_position = Vec2D(0, 0)

    measured = detected.camera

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

    result = PartAlignmentSolution(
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


@dataclass(kw_only=True, frozen=True)
class PartAlignmentSolution:
    detected: PartDetectionResult

    target_position: Vec2D  # in camera space, always (0, 0) (camera center). included for completeness.
    target_rotation: Angle  # in world space

    nozzle_position: Vec2D  # in world space
    nozzle_rotation: Angle  # in world space

    delta_position: Vec2D  # in camera space
    delta_rotation: Angle  # in camera space
    axis_of_rotation: Vec2D  # in camera space
    post_rotation_position: Vec2D  # in camera space

    next_nozzle_position: Vec2D  # in world space
    next_nozzle_rotation: Angle  # in world space


@dataclass(kw_only=True, frozen=True)
class PartAlignmentFailure:
    snapshot: VisionImage


@dataclass(kw_only=True, frozen=True)
class PartAlignmentResult(PartAlignmentSolution):
    # NOTE: PartAlignmentResult is separate from PartAlignmentSolution so that `solve_alignment()` doesn't need to keep
    # track of the snapshot, which makes things a little easier for testing.
    snapshot: VisionImage

    @classmethod
    def create(cls, snapshot: VisionImage, solution: PartAlignmentSolution) -> PartAlignmentResult:
        return cls(snapshot=snapshot, **shallow_asdict(solution))

    def label(self) -> str:
        return f"measured={self.measured::sh}, target={self.target_rotation::sh}, {self.label_motion()})"

    def label_motion(self) -> str:
        return f"Δθ={self.delta_rotation::sh} Δp={self.delta_position::sh}"

    def is_below_tolerance(self, linear_tolerance: float, angular_tolerance: Angle | float) -> bool:
        if isinstance(angular_tolerance, Angle):
            angular_tolerance = angular_tolerance.degrees

        return (
            abs(self.delta_rotation.degrees) < angular_tolerance and self.delta_position.magnitude() < linear_tolerance
        )

    @property
    def measured(self) -> OBBox2D:
        """The part bounding box in camera space before any movement, same as `detected.measured`."""
        return self.detected.camera

    obb_0 = measured

    @cached_property
    def obb_1(self) -> OBBox2D:
        """The part bounding box after rotating to correct angular displacement."""
        m_dt_e = Matrix3.create_rotation(self.delta_rotation, self.axis_of_rotation)
        return self.obb_0.transform(m_dt_e)

    @cached_property
    def obb_2(self) -> OBBox2D:
        """The part bounding box after rotating to correct angular displacement and translating to correct linear
        displacement."""
        m_dp = Matrix3.create_translation(self.delta_position)
        return self.obb_1.transform(m_dp)

    def rotational_motion_info(self) -> tuple[Vec2D, Angle, Angle, float]:
        e = self.axis_of_rotation
        obb_0 = self.obb_0
        obb_1 = self.obb_1
        p_0 = obb_0.center - e
        p_1 = obb_1.center - e
        t_0 = p_0.angle()
        t_1 = p_1.angle()
        r = p_0.magnitude()

        return e, t_0, t_1 - t_0, r

    def linear_motion_info(self):
        p_1 = self.obb_1.center
        p_2 = self.obb_2.center
        return p_1, p_2

    def _make_annotator(self) -> Annotator:
        ann = Annotator(self.snapshot.first_checkpoint)
        ann.darken(0.5)
        ann.zoom_px(1.5)
        ann.draw_camera_pose()
        return ann

    def annotate(self, which: AnnotationTypes):
        match which:
            case False | None:
                return
            case True:
                which = {"result"}
            case str():
                which = {which}
            case set():
                pass

        if "result" in which:
            self.annotate_result()
        if "orbit" in which:
            self.annotate_orbit()
        if "onion" in which:
            self.annotate_onionskin()

    def annotate_result(self) -> Annotator:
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
        start, end = self.linear_motion_info()
        ann.draw_arrow_marker(start, end, space="camera")
        p, start, delta, r = self.rotational_motion_info()
        ann.draw_rotation_marker(p, start, delta, radius=r, draw_extension_lines=False, space="camera", color="last")

        self.snapshot.add_annotation(ann, self.label())
        return ann

    def annotate_orbit(self):
        """Annotates a specialized view showing the estimated axis of rotation and expected part orbit."""
        ann = self._make_annotator()
        e, start, delta, r = self.rotational_motion_info()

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

        self.snapshot.add_annotation(ann, f"{self.label()} (orbit view)")
        return ann

    def annotate_onionskin(self):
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
        p, start, delta, r = self.rotational_motion_info()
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

        self.snapshot.add_annotation(ann, f"{self.label()} (onionskin view)")
        return ann
