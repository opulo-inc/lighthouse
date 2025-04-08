# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Simulate part alignment using the Lumen simulator's visualization features."""

from __future__ import annotations

import argparse
import copy
import time
from pathlib import Path

import numpy as np

from glimmer.common import logging
from glimmer.common.geometry import Angle, Vec2D
from glimmer.simulator import LumenSimulatorState
from glimmer.simulator.visualizer import Visualizer
from glimmer.vision import VisionImage

from .part_alignment import PartAligner
from .part_detection import PartDetector


class SimulatedHost:
    def __init__(self, state: LumenSimulatorState, visualizer: Visualizer | None = None):
        super().__init__()
        self.state = state
        self.visualizer = visualizer or Visualizer()

    @property
    def bottom_camera_position(self) -> Vec2D:
        return Vec2D.create(self.state.bottom_camera_position)

    def move(self, x: float, y: float, z: float, a: float):
        xy = self.bottom_camera_position + Vec2D(x, y)
        self.state.x_axis = xy.x
        self.state.y_axis = xy.y
        self.state.z_axis = self.state.safe_z() + z
        self.state.a_axis = a

    def snapshot(self) -> VisionImage:
        return self.visualizer.bottom_snapshot(self.state)


def simulate_once(
    *,
    initial_state: LumenSimulatorState,
    target_rotation: Angle | float,
    detector: PartDetector,
    save_as: Path | str | None = None,
):
    if not isinstance(target_rotation, Angle):
        target_rotation = Angle(degrees=target_rotation)

    host = SimulatedHost(initial_state)

    aligner = PartAligner(
        move_fn=host.move,
        snapshot_fn=host.snapshot,
        detect_fn=detector,
    )

    aligner.align(
        target_rotation=target_rotation,
        create_annotations={"result"} if save_as else None,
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

    initial_state = LumenSimulatorState(
        left_part=args.part,
        left_pick_rotation=args.pick_rotation,
        left_pick_offset=tuple(args.pick_offset),
        left_runout_circle=tuple(args.runout_circle),
        left_runout_phase=args.runout_phase,
    )

    detector = PartDetector(
        part_radius=args.part_radius,
        light_sensitivity=args.light_sensitivity,
    )

    if not args.pick_rotation_sweep:
        simulate_once(
            initial_state=initial_state,
            target_rotation=args.target_rotation,
            detector=detector,
            save_as=args.out,
        )

        logging.success(f"saved to {args.out}")

        return

    sweep_start, sweep_end = args.pick_rotation_sweep
    logging.info(f"sweeping from {sweep_start} to {sweep_end}, saving to {args.out}...")
    for pick_rotation in np.linspace(-sweep_start, sweep_end, num=20):
        simulate_once(
            initial_state=copy.replace(initial_state, left_pick_rotation=pick_rotation),
            target_rotation=args.target_rotation,
            detector=detector,
            save_as=args.out,
        )
        time.sleep(0.1)


if __name__ == "__main__":
    _main()
