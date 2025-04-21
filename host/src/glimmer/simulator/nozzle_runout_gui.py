# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""A small GUI program for testing out nozzle runout simulation interactively."""

from __future__ import annotations

from typing import cast

import numpy as np

from glimmer.common.geometry import Vec2D
from glimmer.vision.image import VisionImage

from .lumen_simulator import SimulatorState
from .visualizer import Config, Visualizer


def main():
    v = Visualizer(Config(show_debug_markers=False))
    state = SimulatorState()
    nozzle_state = state.left_nozzle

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
        show_part = cv2.getTrackbarPos("show_part", win) > 0

        state.a_axis = a
        nozzle_state.part = "sot-223" if show_part else None
        nozzle_state.runout_circle = (runout_x, runout_y, runout_r)
        nozzle_state.runout_phase = runout_phase
        nozzle_state.pick_offset = (pick_x, pick_y)
        nozzle_state.pick_rotation = pick_a

        state.x_axis, state.y_axis = Vec2D.create(state.bottom_camera.position()) - nozzle_state.offset + Vec2D(x, y)
        v.config.show_debug_markers = show_debug_markers

        render = v.render_bottom_camera(state)

        cv2.imshow(win, VisionImage(render).mat)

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
    cv2.createTrackbar("show_part", win, 0, 1, update)

    update()

    cv2.waitKey()


if __name__ == "__main__":
    main()
