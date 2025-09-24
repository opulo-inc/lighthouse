# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Simulate part alignment using the Lumen simulator's visualization features."""

from __future__ import annotations

import argparse
from pathlib import Path

from rich import print

from glimmer.common.geometry import AngleOrDegrees, TupleXYR, Vec2Like
from glimmer.simulator import Simulator

from .part_detection import PartDetectionError, PartDetector


def simulate_once(
    *,
    part: str | None,
    detector: PartDetector,
    pick_offset: Vec2Like = (0, 0),
    pick_rotation: AngleOrDegrees = 0,
    nozzle_runout: tuple[TupleXYR, float] = ((0, 0, 0), 0),
    simulator: Simulator | None = None,
    save_as: Path | str | None = None,
):
    if simulator is None:
        simulator = Simulator()

    left_nozzle = simulator.lumen.left_nozzle
    left_nozzle.move_to_camera()

    if part is not None:
        left_nozzle.attach_part(definition=part, offset=pick_offset, rotation=pick_rotation)

    left_nozzle.runout_circle, left_nozzle.runout_phase = nozzle_runout

    image = simulator.visualizer.render_bottom()

    try:
        result = detector(image)
    except PartDetectionError as err:
        result = err

    if save_as:
        result.save_chart(save_as)
        print(f"saved to {save_as}")

    return result


def _main():
    parser = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("--part", type=str, default="SOT-223")
    parser.add_argument("--pick-offset", type=float, nargs=2, default=(0, 0))
    parser.add_argument("--pick-rotation", type=float, default=0)
    parser.add_argument("--runout-circle", type=float, nargs=3, default=(0, 0, 0))
    parser.add_argument("--runout-phase", type=float, default=0)
    parser.add_argument("--part-diameter", type=float, default=100)
    parser.add_argument("--light-sensitivity", type=float, default=0.5)
    parser.add_argument("--out", "-o", type=Path, default=Path("results.png"))

    args = parser.parse_args()

    detector = PartDetector(
        part_diameter_mm=args.part_diameter,
        light_sensitivity=args.light_sensitivity,
        create_detailed_checkpoints=True,
    )

    result = simulate_once(
        part=args.part,
        detector=detector,
        pick_rotation=args.pick_rotation,
        pick_offset=tuple(args.pick_offset),
        nozzle_runout=(tuple(args.runout_circle), args.runout_phase),
        save_as=args.out,
    )

    print(result)


if __name__ == "__main__":
    _main()
