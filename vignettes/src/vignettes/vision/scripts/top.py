# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import cast

import cv2
import numpy as np

from vignettes.vision import vision_helpers


def run(in_frame):
    print(f"Frame size: {in_frame.shape[1]}x{in_frame.shape[0]}")

    # Prepare frame for circle detection.
    frame = vision_helpers.to_grayscale(in_frame)
    # Masking is applied to discard contours outside of the central area.
    frame = vision_helpers.mask_circle(frame, radius=220)
    # Blurring improves the accuracy of the Hough circle algorithm
    frame = vision_helpers.blur(frame, factor=7)

    circles = cv2.HoughCircles(
        frame,
        cv2.HOUGH_GRADIENT_ALT,
        dp=1.5,
        minDist=200,
        param1=1000,
        param2=0.85,
        minRadius=20,
    )

    # Draw debug information onto the output frame
    out = in_frame.copy()

    debug_mask = vision_helpers.binary_to_colormask(frame, [0, 0, 1], [1, 1, 1])
    out = cv2.multiply(out, debug_mask)
    vision_helpers.draw_crosshairs(out)

    if circles is None:
        print("No circles found")
        return out

    circles = np.around(cast(np.ndarray, circles)).astype(np.uint16)[0]
    smallest_circle = circles[0]

    print("Circles:")
    for c in circles:
        x, y, r = c
        cv2.circle(out, [x, y], r, (255, 255, 100), 3, cv2.LINE_AA)

        print(f"- [{x:.0f}, {y:.0f}] ⌀ {r*2:.0f}")

        if r < smallest_circle[2]:
            smallest_circle = c

    cv2.circle(out, smallest_circle[:2], smallest_circle[2], (100, 255, 100), 5, cv2.LINE_AA)

    cv2.rectangle(out, (0, 0), (350, 100), (0, 0, 0), cv2.FILLED)
    vision_helpers.draw_text(
        out,
        f"Center: {smallest_circle[0]}, {smallest_circle[1]}",
        position=[20, 40],
    )
    vision_helpers.draw_text(
        out,
        f"Diameter: {smallest_circle[2] * 2}",
        position=[20, 80],
    )

    return out
