# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""A small GUI program for testing out nozzle runout simulation interactively."""

from __future__ import annotations

from typing import cast

import numpy as np

from glimmer.simulator.lumen_simulator import LumenSimulatorState
from glimmer.vision.image import VisionImage

from .visualizer import Config, Visualizer


def main():
    v = Visualizer(Config(show_debug_markers=True))
    state = LumenSimulatorState()
    render = None

    win = "window"

    def update(*args, **kwargs):
        nonlocal state, render, win
        a = cv2.getTrackbarPos("nozzle", win)
        runout_r = cv2.getTrackbarPos("runout_r", win) / 100 * 5.0
        runout_x = cast(float, np.interp(cv2.getTrackbarPos("runout_x", win), [0, 100], [-5, 5]))
        runout_y = cast(float, np.interp(cv2.getTrackbarPos("runout_y", win), [0, 100], [-5, 5]))
        runout_phase = cast(float, np.interp(cv2.getTrackbarPos("runout_phase", win), [0, 100], [-360, 360]))
        pick_x = cast(float, np.interp(cv2.getTrackbarPos("pick_x", win), [0, 100], [-5, 5]))
        pick_y = cast(float, np.interp(cv2.getTrackbarPos("pick_y", win), [0, 100], [-5, 5]))
        pick_a = cast(float, np.interp(cv2.getTrackbarPos("pick_a", win), [0, 100], [-360, 360]))

        x, y = state.bottom_camera_position
        state = LumenSimulatorState(
            x_axis=x,
            y_axis=y,
            a_axis=a,
            left_part="sot-223",
            left_runout_circle=(runout_x, runout_y, runout_r),
            left_runout_phase=runout_phase,
            left_pick_offset=(pick_x, pick_y),
            left_pick_rotation=pick_a,
        )
        render = v.render_bottom_camera(state)
        cv2.imshow(win, VisionImage(render).mat)

    import cv2

    cv2.setWindowTitle(win, "visualizer")
    cv2.createTrackbar("nozzle", win, 0, 360, update)
    cv2.createTrackbar("runout_r", win, 0, 100, update)
    cv2.createTrackbar("runout_x", win, 50, 100, update)
    cv2.createTrackbar("runout_y", win, 50, 100, update)
    cv2.createTrackbar("runout_phase", win, 50, 100, update)
    cv2.createTrackbar("pick_x", win, 50, 100, update)
    cv2.createTrackbar("pick_y", win, 50, 100, update)
    cv2.createTrackbar("pick_a", win, 50, 100, update)

    update()

    cv2.waitKey()


if __name__ == "__main__":
    main()
