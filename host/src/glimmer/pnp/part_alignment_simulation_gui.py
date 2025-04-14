# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""A small GUI program for testing out part alignment simulation interactively."""

from __future__ import annotations

from typing import cast

import cv2
import numpy as np

from glimmer.simulator import LumenSimulatorState
from glimmer.vision import VisionImage

from .part_alignment_simulation import simulate_once
from .vision.part_detection import PartDetector


def _main():
    win = "window"

    def update(*args, **kwargs):
        target_rotation = cast(float, np.interp(cv2.getTrackbarPos("target", win), [0, 100], [-180, 180]))
        runout_r = cv2.getTrackbarPos("runout_r", win) / 100 * 5.0
        runout_x = cast(float, np.interp(cv2.getTrackbarPos("runout_x", win), [0, 100], [-5, 5]))
        runout_y = cast(float, np.interp(cv2.getTrackbarPos("runout_y", win), [0, 100], [-5, 5]))
        runout_phase = cast(float, np.interp(cv2.getTrackbarPos("runout_phase", win), [0, 100], [-360, 360]))
        pick_x = cast(float, np.interp(cv2.getTrackbarPos("pick_x", win), [0, 100], [-5, 5]))
        pick_y = cast(float, np.interp(cv2.getTrackbarPos("pick_y", win), [0, 100], [-5, 5]))
        pick_a = cast(float, np.interp(cv2.getTrackbarPos("pick_a", win), [0, 100], [-360, 360]))

        state = LumenSimulatorState(
            a_axis=0,
            left_part="sot-223",
            left_runout_circle=(runout_x, runout_y, runout_r),
            left_runout_phase=runout_phase,
            left_pick_offset=(pick_x, pick_y),
            left_pick_rotation=pick_a,
        )
        state.x_axis, state.y_axis = state.bottom_camera_position

        detector = PartDetector(
            part_radius=200,
            light_sensitivity=0.1,
        )

        aligner = simulate_once(
            initial_state=state,
            target_rotation=target_rotation,
            detector=detector,
        )

        chart = aligner.chart_results()

        cv2.imshow(win, VisionImage(chart.canvas).mat)

    update()

    cv2.setWindowTitle(win, "visualizer")
    cv2.createTrackbar("target", win, 0, 100, lambda _: update())
    cv2.createTrackbar("runout_r", win, 0, 100, lambda _: update())
    cv2.createTrackbar("runout_x", win, 50, 100, lambda _: update())
    cv2.createTrackbar("runout_y", win, 50, 100, lambda _: update())
    cv2.createTrackbar("runout_phase", win, 50, 100, lambda _: update())
    cv2.createTrackbar("pick_x", win, 50, 100, lambda _: update())
    cv2.createTrackbar("pick_y", win, 50, 100, lambda _: update())
    cv2.createTrackbar("pick_a", win, 50, 100, lambda _: update())

    update()

    cv2.waitKey()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    _main()
