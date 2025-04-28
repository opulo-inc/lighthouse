# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""A small GUI program for testing out nozzle runout simulation interactively."""

from __future__ import annotations

from typing import cast

import numpy as np

from glimmer.common.geometry import Vec2
from glimmer.vision import VisionImage

from .lumen_simulator import SimulatorState
from .state import Part
from .visualizer import Visualizer


def main():
    visualizer = Visualizer()
    state = SimulatorState()
    nozzle_state = state.left_nozzle
    all_parts = [None, *Part.all_parts()]

    win = "window"

    def update(*args, **kwargs):
        x = cast(float, np.interp(cv2.getTrackbarPos("nozzle_x", win), [0, 100], [-10, 10]))
        y = cast(float, np.interp(cv2.getTrackbarPos("nozzle_y", win), [0, 100], [-10, 10]))
        a = cv2.getTrackbarPos("nozzle_a", win)
        runout_r = cv2.getTrackbarPos("runout_r", win) / 100 * 5.0
        runout_x = cast(float, np.interp(cv2.getTrackbarPos("runout_x", win), [0, 100], [-5, 5]))
        runout_y = cast(float, np.interp(cv2.getTrackbarPos("runout_y", win), [0, 100], [-5, 5]))
        runout_phase = cast(float, np.interp(cv2.getTrackbarPos("runout_phase", win), [0, 100], [-360, 360]))
        pick_x = cast(float, np.interp(cv2.getTrackbarPos("pick_x", win), [0, 100], [-5, 5]))
        pick_y = cast(float, np.interp(cv2.getTrackbarPos("pick_y", win), [0, 100], [-5, 5]))
        pick_a = cast(float, np.interp(cv2.getTrackbarPos("pick_a", win), [0, 100], [-360, 360]))
        show_debug_markers = cv2.getTrackbarPos("show_debug_markers", win) > 0
        show_part = cv2.getTrackbarPos("show_part", win)

        state.a_axis = a
        nozzle_state.set_part(all_parts[show_part])
        nozzle_state.runout_circle = (runout_x, runout_y, runout_r)
        nozzle_state.runout_phase = runout_phase
        nozzle_state.pick_offset = (pick_x, pick_y)
        nozzle_state.pick_rotation = pick_a

        state.x_axis, state.y_axis = state.bottom_camera.position() - nozzle_state.offset + Vec2(x, y)
        state.visualizer.show_debug_markers = show_debug_markers

        render = VisionImage(visualizer.render_bottom_camera(state))

        render.to_colorspace("BGRA")
        cv2.imshow(win, render.mat)

    import cv2

    cv2.setWindowTitle(win, "visualizer")
    cv2.createTrackbar("nozzle_x", win, 50, 100, update)
    cv2.createTrackbar("nozzle_y", win, 50, 100, update)
    cv2.createTrackbar("nozzle_a", win, 0, 360, update)
    cv2.createTrackbar("runout_r", win, 0, 100, update)
    cv2.createTrackbar("runout_x", win, 50, 100, update)
    cv2.createTrackbar("runout_y", win, 50, 100, update)
    cv2.createTrackbar("runout_phase", win, 50, 100, update)
    cv2.createTrackbar("pick_x", win, 50, 100, update)
    cv2.createTrackbar("pick_y", win, 50, 100, update)
    cv2.createTrackbar("pick_a", win, 50, 100, update)
    cv2.createTrackbar("show_debug_markers", win, 0, 1, update)
    cv2.createTrackbar("show_part", win, 0, len(all_parts) - 1, update)

    update()

    cv2.waitKey()


if __name__ == "__main__":
    main()
