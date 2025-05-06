# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""A small GUI program for testing out part alignment simulation interactively."""

from __future__ import annotations

from typing import cast

import cv2
import numpy as np

from glimmer.simulator import PartInfo, Simulator
from glimmer.vision import VisionImage

from .part_alignment_simulation import simulate_once
from .vision.part_detection import PartDetectionError, PartDetector


def _main():
    win = "window"
    all_parts = [*PartInfo.list()]
    simulator = Simulator()

    def update(*args, **kwargs):
        target_rotation = cast(float, np.interp(cv2.getTrackbarPos("target", win), [0, 100], [-180, 180]))
        runout_r = cv2.getTrackbarPos("runout_r", win) / 100 * 5.0
        runout_x = cast(float, np.interp(cv2.getTrackbarPos("runout_x", win), [0, 100], [-5, 5]))
        runout_y = cast(float, np.interp(cv2.getTrackbarPos("runout_y", win), [0, 100], [-5, 5]))
        runout_phase = cast(float, np.interp(cv2.getTrackbarPos("runout_phase", win), [0, 100], [-360, 360]))
        pick_x = cast(float, np.interp(cv2.getTrackbarPos("pick_x", win), [0, 100], [-5, 5]))
        pick_y = cast(float, np.interp(cv2.getTrackbarPos("pick_y", win), [0, 100], [-5, 5]))
        pick_a = cast(float, np.interp(cv2.getTrackbarPos("pick_a", win), [0, 100], [-360, 360]))
        sensitivity = cast(float, np.interp(cv2.getTrackbarPos("sensitivity", win), [0, 1000], [0.0, 1.0]))
        show_part = cv2.getTrackbarPos("show_part", win)
        gamma = cast(float, np.interp(cv2.getTrackbarPos("gamma", win), [0, 100], [0.5, 2.0]))

        simulator.lumen.bottom_camera.gamma = gamma

        detector = PartDetector(
            part_diameter_mm=100,
            light_sensitivity=sensitivity,
        )

        try:
            aligner = simulate_once(
                part=all_parts[show_part],
                pick_offset=(pick_x, pick_y),
                pick_rotation=pick_a,
                nozzle_runout=((runout_x, runout_y, runout_r), runout_phase),
                target_rotation=target_rotation,
                detector=detector,
                simulator=simulator,
            )
        except PartDetectionError:
            return

        chart = aligner.chart_results()

        cv2.imshow(win, VisionImage(chart.canvas).to_colorspace("BGRA").mat)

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
    cv2.createTrackbar("sensitivity", win, 10, 1000, lambda _: update())
    cv2.createTrackbar("show_part", win, 0, len(all_parts) - 1, update)
    cv2.createTrackbar("gamma", win, 50, 100, update)

    update()

    cv2.waitKey()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    _main()
