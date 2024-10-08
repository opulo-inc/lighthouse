# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import cv2
import numpy as np

from vignettes.vision import vision_helpers


def run(in_frame):
    print(f"Frame size: {in_frame.shape[1]}x{in_frame.shape[0]}")

    # Prepare frame for contour detection.
    frame = vision_helpers.to_grayscale(in_frame)
    # Masking is applied to discard contours outside of the central area.
    frame = vision_helpers.mask_circle(frame, radius=300)
    # Blurring is applied to coalesce adjacent smaller areas into a single
    # contour.
    frame = vision_helpers.blur(frame, factor=5)
    # Thresholding drops all but the brightest pixels which *should* be the
    # metallic pins on the component provided that exposure is set correctly.
    frame = vision_helpers.threshold(frame, min=220)

    # Detect contours and filter out any that are too small or large to be
    # part of a component.
    all_contours = vision_helpers.contours(frame)
    contours = list(vision_helpers.filter_contours_by_area(all_contours, min=20, max=10000))
    print(f"Total contours: {len(all_contours)}")
    print(f"Filtered contours: {len(contours)}")

    # Combine all of the contours into oriented bounding box, which should
    # now represent the extent and orientation of the component on the nozzle.
    bounding_contour = vision_helpers.combine_contours(contours)
    area = cv2.contourArea(bounding_contour)
    bounding_rect = cv2.minAreaRect(bounding_contour)
    center, size, angle = bounding_rect
    offset = np.intp([center[0] - frame.shape[1] / 2, center[1] - frame.shape[0] / 2])  # type: ignore

    print("Bounding contour:")
    print(f"- Center: {center}")
    print(f"- Size: {size}")
    print(f"- Angle: {angle}")
    print(f"- Area: {area}")
    print(f"Offset from center: {offset}")

    # Draw debug information onto the output frame
    out = in_frame.copy()

    debug_mask = vision_helpers.binary_to_colormask(frame, [0, 0, 1], [1, 1, 1])
    out = cv2.multiply(out, debug_mask)
    vision_helpers.draw_crosshairs(out)
    vision_helpers.draw_oriented_bounding_box(out, bounding_rect)

    cv2.rectangle(out, (0, 0), (350, 150), (0, 0, 0), cv2.FILLED)
    vision_helpers.draw_text(
        out,
        f"Angle: {angle:.1f}deg",
        position=[20, 40],
    )
    vision_helpers.draw_text(
        out,
        f"Offset: {offset}",
        position=[20, 80],
    )
    vision_helpers.draw_text(
        out,
        f"Area: {area:.0f}px2",
        position=[20, 120],
    )

    return out
