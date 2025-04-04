# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common.geometry import CameraPosedValue, Circle, Vec2D
from glimmer.vision import Annotator, VisionImage, find_concentric_circles


class NozzleTipResult(CameraPosedValue[Circle]):
    pass


def detect_nozzle(
    img: VisionImage,
    *,
    min_radius: float = 1,
    max_radius: float = 700,
    min_circularity: float = 0.9,
    blur_ksize: int = 7,
    canny_high_threshold: int = 200,
    circle_filter_position_tolerance: float = 10,
    circle_filter_radius_tolerance: float = 10,
    crop_size: int | None = 700,
    create_annotations: bool = True,
) -> NozzleTipResult | None:
    """Nozzle tip detection using concentric circle analysis.

    Parameters:
    - `min_circularity` determines how circular candidate contours must be. In testing, `0.92` appears to be a good
      value for this for a variety of nozzles. Lower values start including false circles, higher values, especially
      above `0.95`, end up excluding very small circles which generally harms the overall result.

    See `find_concentric_circles()` for details on other parameters. The defaults here are chosen specifically for
    nozzle detection.
    """

    if crop_size:
        img.crop_centered(crop_size, crop_size)

    circle_groups = find_concentric_circles(
        img,
        min_radius=min_radius,
        max_radius=max_radius,
        min_circularity=min_circularity,
        blur_ksize=blur_ksize,
        canny_high_threshold=canny_high_threshold,
        circle_filter_position_tolerance=circle_filter_position_tolerance,
        circle_filter_radius_tolerance=circle_filter_radius_tolerance,
        create_annotations=create_annotations,
    )

    if not circle_groups:
        return None

    # If there's more than one group of circles, find the group closest to the center of the camera.
    if len(circle_groups) == 1:
        circles = circle_groups[0]
    else:
        center = img.camera_pose.image_center
        largest_circles = [group[0] for group in circle_groups]
        distances = [(center - Vec2D(x, y)).squared_magnitude() for x, y, _ in largest_circles]
        sorted_indexes = sorted(enumerate(distances), key=lambda v: v[1])
        circles = circle_groups[sorted_indexes[0][0]]

    # Step 5: Choose the nozzle position as the smallest remaining circle, as, at this point, it should be the smallest
    # circle in a series of concentric circles.

    if not circles:
        return None

    final_circle_px = Circle(circles[-1])
    final_circle = NozzleTipResult.create_from_image_space(final_circle_px, camera_pose=img.camera_pose)

    if create_annotations:
        ann = Annotator(img.first_checkpoint)
        ann.darken(0.7)
        ann.draw_camera_pose()
        ann.draw_circle_marker(*final_circle.camera, space="camera", label=f"{final_circle.camera:0.2f:ds} mm")
        img.add_annotation(ann, "result")

    return final_circle
