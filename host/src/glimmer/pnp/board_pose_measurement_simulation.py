# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Simulate board pose measurement using the Lumen simulator's visualization features."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

from glimmer.common import logging
from glimmer.common.geometry import Vec2Like
from glimmer.common.geometry.angle import AngleOrDegrees
from glimmer.pnp._test_helpers import load_reference_placements
from glimmer.pnp.board_posed_placements import BoardPosedPlacements
from glimmer.pnp.calibration.simulated_robots import SimulatedCameraRobot
from glimmer.pnp.placement_info import PlacementInfo
from glimmer.simulator import SimulatorState
from glimmer.simulator.state import BoardInfo, BoardState
from glimmer.vision.annotation import Annotator

from .board_pose_measurement import BoardPoseMeasurer


@dataclass(kw_only=True)
class SimulatedRobot(SimulatedCameraRobot):
    pass


def simulate_once(
    *,
    board: BoardInfo | str,
    placements: dict[str, PlacementInfo],
    fiducial_world_positions: dict[str, Vec2Like],
    board_position: Vec2Like = (0, 0),
    board_rotation: AngleOrDegrees = 0,
    initial_state: SimulatorState | None = None,
    save_as: Path | str | None = None,
    save_fiducial_timelines: bool = False,
):
    if initial_state is None:
        initial_state = SimulatorState()

    if isinstance(board, str):
        board = BoardInfo.load(board)

    initial_state.boards.append(BoardState(info=board, position=board_position, rotation=board_rotation))

    robot = SimulatedRobot(state_=initial_state)
    robot.visualizer_.render_board(state=robot.state_).save("board-view.png")

    seeker = robot.create_fiducial_seeker(save_timelines=save_fiducial_timelines)

    measurer = BoardPoseMeasurer()

    for ref, world_pos in fiducial_world_positions.items():
        placement = placements[ref]
        measurer.measure_fiducial(
            ref=placement.reference,
            seeker=seeker,
            board_position=placement.position,
            approx_world_position=world_pos,
        )

    pose = measurer.estimate_board_pose()
    posed = BoardPosedPlacements(
        board_pose=pose,
        placements=placements,
    )

    if save_as:
        board_view = robot.visualizer_.render_board(state=robot.state_)
        ann = Annotator(board_view)
        for placement in posed:
            placement.draw(annotator=ann, label="ref")
        ann.save(save_as)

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

    placements = load_reference_placements()

    simulate_once(
        board="ftp",
        placements=placements,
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
