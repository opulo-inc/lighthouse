# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Simulate board pose measurement using the Lumen simulator's visualization features."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

from glimmer.common import logging
from glimmer.common.geometry import AngleOrDegrees, Vec2Like
from glimmer.simulator import BoardDefinition, Simulator
from glimmer.vision import Annotator

from . import reference_data
from .board_pose_measurement import BoardPoseMeasurer
from .board_posed_placements import BoardPosedPlacements
from .calibration.simulated_robots import SimulatedCameraRobot
from .placement_pose import PlacementPose


@dataclass(kw_only=True)
class SimulatedRobot(SimulatedCameraRobot):
    pass


def simulate_once(
    *,
    board: BoardDefinition | str,
    placement_poses: dict[str, PlacementPose],
    fiducial_world_positions: dict[str, Vec2Like],
    board_position: Vec2Like = (0, 0),
    board_rotation: AngleOrDegrees = 0,
    simulator: Simulator | None = None,
    save_as: Path | str | None = None,
    save_fiducial_timelines: bool = False,
):
    if simulator is None:
        simulator = Simulator()

    if save_as is not None:
        save_as = Path(save_as)

    board = BoardDefinition.create(board)

    simulator.lumen.add_board(definition=board, position=board_position, rotation=board_rotation)
    robot = SimulatedRobot(simulator_=simulator)

    seeker = robot.create_fiducial_seeker()

    measurer = BoardPoseMeasurer()

    for ref, world_pos in fiducial_world_positions.items():
        placement = placement_poses[ref]
        result = measurer.measure_fiducial(
            ref=placement.name,
            seeker=seeker,
            board_position=placement.local_position,
            approx_world_position=world_pos,
        )

        if save_as:
            result.save_charts(save_as.with_stem(f"{save_as.stem}-fid-{ref}"))

    pose = measurer.estimate_board_pose()
    posed = BoardPosedPlacements.create(
        board_pose=pose,
        placement_poses=placement_poses,
    )

    if save_as:
        board_view = simulator.visualizer.render_board()
        ann = Annotator(board_view)
        for placement in posed:
            placement.draw(annotator=ann, label="name")
        ann.save(save_as, unique=False)

    return posed


def _main():
    parser = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("--board-position", type=float, nargs=2, default=(0, 0))
    parser.add_argument("--board-rotation", type=float, default=0)
    parser.add_argument("--fid-1", type=float, nargs=2, default=(62.5, 5.0))
    parser.add_argument("--fid-2", type=float, nargs=2, default=(12.5, 70.0))
    parser.add_argument("--fid-3", type=float, nargs=2, default=(62.5, 70.0))
    parser.add_argument("--out", "-o", type=Path, default=Path("results.png"))

    args = parser.parse_args()

    placement_poses = reference_data.create_placement_poses()

    simulate_once(
        board="ftp",
        placement_poses=placement_poses,
        fiducial_world_positions={
            "FID1": tuple(args.fid_1),
            "FID2": tuple(args.fid_2),
            "FID3": tuple(args.fid_3),
        },
        board_position=tuple(args.board_position),
        board_rotation=args.board_rotation,
        save_as=args.out,
    )

    logging.success(f"saved to {args.out}")


if __name__ == "__main__":
    _main()
