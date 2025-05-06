# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Simulate part alignment using the Lumen simulator's visualization features."""

from __future__ import annotations

import argparse
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from glimmer.common import logging
from glimmer.common.geometry import Angle, AngleOrDegrees, TupleXYR, Vec2Like
from glimmer.common.geometry.vec2 import Vec2
from glimmer.simulator import Simulator

from .calibration.simulated_robots import SimulatedNozzleRobot
from .part_alignment import PartAligner
from .vision.part_detection import PartDetectionError, PartDetector


@dataclass(kw_only=True)
class SimulatedRobot(SimulatedNozzleRobot):
    def move_xya(self, x: float, y: float, a: float):
        xy = self.bottom_camera_position() + Vec2(x, y)
        self.move(*xy)
        self.rotate(a)


def simulate_once(
    *,
    part: str | None,
    target_rotation: AngleOrDegrees,
    detector: PartDetector,
    pick_offset: Vec2Like = (0, 0),
    pick_rotation: AngleOrDegrees = 0,
    nozzle_runout: tuple[TupleXYR, float] = ((0, 0, 0), 0),
    simulator: Simulator | None = None,
    save_as: Path | str | None = None,
):
    target_rotation = Angle(degrees=target_rotation)

    if simulator is None:
        simulator = Simulator()

    left_nozzle = simulator.lumen.left_nozzle
    if part is not None:
        left_nozzle.attach_part(part, offset=pick_offset, rotation=pick_rotation)
    left_nozzle.runout_circle, left_nozzle.runout_phase = nozzle_runout
    robot = SimulatedRobot(simulator_=simulator, nozzle_=left_nozzle)

    aligner = PartAligner(
        move_fn=robot.move_xya,
        capture_image_fn=robot.capture_image,
        detect_fn=detector,
    )

    try:
        aligner.align(
            target_rotation=target_rotation,
        )

        if save_as:
            aligner.chart_results().save(save_as)
    except PartDetectionError as err:
        if save_as:
            err.save_timeline_chart(save_as)
        raise

    return aligner


def _main():
    parser = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("--target-rotation", type=float, default=0)
    parser.add_argument("--part", type=str, default="SOT-223")
    parser.add_argument("--pick-offset", type=float, nargs=2, default=(0, 0))
    parser.add_argument("--pick-rotation", type=float, default=0)
    parser.add_argument("--pick-rotation-sweep", nargs=2, type=float, default=None)
    parser.add_argument("--runout-circle", type=float, nargs=3, default=(0, 0, 0))
    parser.add_argument("--runout-phase", type=float, default=0)
    parser.add_argument("--part-diameter", type=float, default=100)
    parser.add_argument("--light-sensitivity", type=float, default=0.1)
    parser.add_argument("--out", "-o", type=Path, default=Path("results.png"))

    args = parser.parse_args()

    detector = PartDetector(
        part_diameter_mm=args.part_diameter,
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
