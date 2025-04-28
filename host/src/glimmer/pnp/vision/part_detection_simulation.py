# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Simulate part alignment using the Lumen simulator's visualization features."""

from __future__ import annotations

import argparse
from pathlib import Path

from glimmer.common.geometry import AngleOrDegrees, TupleXYR, Vec2Like
from glimmer.simulator import SimulatorState, Visualizer

from .part_detection import PartDetectionError, PartDetector


def simulate_once(
    *,
    part: str | None,
    detector: PartDetector,
    pick_offset: Vec2Like = (0, 0),
    pick_rotation: AngleOrDegrees = 0,
    nozzle_runout: tuple[TupleXYR, float] = ((0, 0, 0), 0),
    save_as: Path | str | None = None,
    state: SimulatorState | None = None,
):
    if state is None:
        state = SimulatorState()

    state.set_left_nozzle_position(state.bottom_camera.position())
    state.left_nozzle.set_part(part, pick_offset=pick_offset, pick_rotation=pick_rotation)
    state.left_nozzle.runout_circle, state.left_nozzle.runout_phase = nozzle_runout

    visualizer = Visualizer()
    image = visualizer.capture_bottom_image(state)

    try:
        result = detector(image)
    except PartDetectionError as err:
        result = err

    if save_as:
        result.save_timeline_chart(save_as)
        print(f"saved to {save_as}")

    return result


def _main():
    parser = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("--part", type=str, default="SOT-223")
    parser.add_argument("--pick-offset", type=float, nargs=2, default=(0, 0))
    parser.add_argument("--pick-rotation", type=float, default=0)
    parser.add_argument("--runout-circle", type=float, nargs=3, default=(0, 0, 0))
    parser.add_argument("--runout-phase", type=float, default=0)
    parser.add_argument("--part-radius", type=float, default=200)
    parser.add_argument("--light-sensitivity", type=float, default=0.5)
    parser.add_argument("--out", "-o", type=Path, default=Path("results.png"))

    args = parser.parse_args()

    detector = PartDetector(
        part_radius=args.part_radius,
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
