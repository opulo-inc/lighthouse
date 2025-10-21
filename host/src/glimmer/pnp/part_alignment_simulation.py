# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Simulate part alignment using the Lumen simulator's visualization features."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import override

import numpy as np

from glimmer.common import logging
from glimmer.common.geometry import Angle, AngleOrDegrees, TupleXYR, Vec2Like
from glimmer.pnp.part_alignment import PartAlignmentResult
from glimmer.simulator import SimulatedNozzleRobot, Simulator

from .part_alignment import IRobot, PartAligner
from .vision.part_detection import PartDetectionError, PartDetector


@dataclass(kw_only=True)
class SimulatedRobot(IRobot):
    nozzle_robot: SimulatedNozzleRobot

    @classmethod
    def create(cls, simulator: Simulator):
        return cls(nozzle_robot=SimulatedNozzleRobot.create_left(simulator))

    @override
    def position(self):
        return self.nozzle_robot.nozzle_.xy() - self.nozzle_robot.bottom_camera_position()

    @override
    def move(self, xy) -> None:
        xy = self.nozzle_robot.bottom_camera_position() + xy
        self.nozzle_robot.move(*xy)

    @override
    def rotation(self):
        return self.nozzle_robot.nozzle_.r()

    @override
    def rotate(self, angle) -> None:
        self.nozzle_robot.rotate(angle.degrees)

    @override
    def capture_image(self):
        return self.nozzle_robot.capture_bottom_image()


def simulate_once(
    *,
    part: str | None,
    detector: PartDetector,
    target_rotation: AngleOrDegrees,
    rotation_in_tape: AngleOrDegrees = 0,
    pick_offset: Vec2Like = (0, 0),
    pick_rotation: AngleOrDegrees = 0,
    nozzle_runout: tuple[TupleXYR, float] = ((0, 0, 0), 0),
    simulator: Simulator | None = None,
) -> PartAlignmentResult | PartDetectionError:
    target_rotation = Angle(degrees=target_rotation)
    rotation_in_tape = Angle(degrees=rotation_in_tape)
    pick_rotation = Angle(degrees=pick_rotation)

    if simulator is None:
        simulator = Simulator()

    left_nozzle = simulator.lumen.left_nozzle

    if part is not None:
        rotation = rotation_in_tape + pick_rotation
        left_nozzle.attach_part(definition=part, offset=pick_offset, rotation=rotation)

    left_nozzle.runout_circle, left_nozzle.runout_phase = nozzle_runout
    robot = SimulatedRobot.create(simulator)

    aligner = PartAligner(
        robot=robot,
        detector=detector,
    )

    try:
        result = aligner.align(
            target_rotation=target_rotation,
            initial_rotation=rotation_in_tape,
        )
    except PartDetectionError as err:
        return err
    else:
        return result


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
        result = simulate_once(
            part=args.part,
            target_rotation=args.target_rotation,
            detector=detector,
            pick_rotation=args.pick_rotation,
            pick_offset=tuple(args.pick_offset),
            nozzle_runout=(tuple(args.runout_circle), args.runout_phase),
        )

        result.create_chart().save(args.out)

        logging.success(f"saved to {args.out}")

        return

    sweep_start, sweep_end = args.pick_rotation_sweep
    logging.info(f"sweeping from {sweep_start} to {sweep_end}, saving to {args.out}...")
    for pick_rotation in np.linspace(-sweep_start, sweep_end, num=20):
        result = simulate_once(
            part=args.part,
            target_rotation=args.target_rotation,
            detector=detector,
            pick_rotation=pick_rotation,
            pick_offset=tuple(args.pick_offset),
            nozzle_runout=(tuple(args.runout_circle), args.runout_phase),
        )
        result.create_chart().save(args.out)


if __name__ == "__main__":
    _main()
