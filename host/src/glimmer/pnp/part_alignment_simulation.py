# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Simulate part alignment using the Lumen simulator's visualization features."""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np

from glimmer.common import logging
from glimmer.common.geometry import Angle, TupleXYR, Vec2, Vec2Like
from glimmer.common.geometry.angle import AngleOrDegrees
from glimmer.simulator import SimulatorState, Visualizer
from glimmer.vision import VisionImage

from .part_alignment import PartAligner
from .vision.part_detection import PartDetector


class SimulatedRobot:
    def __init__(self, state: SimulatorState, visualizer: Visualizer | None = None):
        super().__init__()
        self.state = state
        self.visualizer = visualizer or Visualizer()

    def bottom_camera_position(self) -> Vec2:
        return self.state.bottom_camera.position()

    def move(self, x: float, y: float, a: float):
        xy = self.bottom_camera_position() - self.state.left_nozzle.offset + Vec2(x, y)
        self.state.x_axis = xy.x
        self.state.y_axis = xy.y
        self.state.a_axis = a

    def capture_image(self) -> VisionImage:
        return self.visualizer.capture_bottom_image(self.state)


def simulate_once(
    *,
    part: str,
    target_rotation: AngleOrDegrees,
    detector: PartDetector,
    initial_state: SimulatorState | None = None,
    pick_offset: Vec2Like = (0, 0),
    pick_rotation: AngleOrDegrees = 0,
    nozzle_runout: tuple[TupleXYR, float] = ((0, 0, 0), 0),
    save_as: Path | str | None = None,
):
    target_rotation = Angle(degrees=target_rotation)

    if initial_state is None:
        initial_state = SimulatorState()

    initial_state.left_nozzle.part = part
    initial_state.left_nozzle.pick_offset = pick_offset
    initial_state.left_nozzle.pick_rotation = pick_rotation
    initial_state.left_nozzle.runout_circle, initial_state.left_nozzle.runout_phase = nozzle_runout

    host = SimulatedRobot(initial_state)

    aligner = PartAligner(
        move_fn=host.move,
        capture_image_fn=host.capture_image,
        detect_fn=detector,
    )

    aligner.align(
        target_rotation=target_rotation,
    )

    if save_as:
        aligner.chart_results().save(save_as)

    return aligner


def _main():
    parser = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("--target-rotation", type=float, default=0)
    parser.add_argument("--part", type=str, default="sot-223")
    parser.add_argument("--pick-offset", type=float, nargs=2, default=(0, 0))
    parser.add_argument("--pick-rotation", type=float, default=0)
    parser.add_argument("--pick-rotation-sweep", nargs=2, type=float, default=None)
    parser.add_argument("--runout-circle", type=float, nargs=3, default=(0, 0, 0))
    parser.add_argument("--runout-phase", type=float, default=0)
    parser.add_argument("--part-radius", type=float, default=200)
    parser.add_argument("--light-sensitivity", type=float, default=0.1)
    parser.add_argument("--out", "-o", type=Path, default=Path("results.png"))

    args = parser.parse_args()

    detector = PartDetector(
        part_radius=args.part_radius,
        light_sensitivity=args.light_sensitivity,
    )

    if not args.pick_rotation_sweep:
        simulate_once(
            part=args.part,
            target_rotation=args.target_rotation,
            detector=detector,
            pick_rotation=args.pick_rotation,
            pick_offset=tuple(args.pick_offset),
            nozzle_runout=(tuple(args.runout_circle), args.runout_phase),
            save_as=args.out,
        )

        logging.success(f"saved to {args.out}")

        return

    sweep_start, sweep_end = args.pick_rotation_sweep
    logging.info(f"sweeping from {sweep_start} to {sweep_end}, saving to {args.out}...")
    for pick_rotation in np.linspace(-sweep_start, sweep_end, num=20):
        simulate_once(
            part=args.part,
            target_rotation=args.target_rotation,
            detector=detector,
            pick_rotation=pick_rotation,
            pick_offset=tuple(args.pick_offset),
            nozzle_runout=(tuple(args.runout_circle), args.runout_phase),
            save_as=args.out,
        )
        time.sleep(0.1)


if __name__ == "__main__":
    _main()
