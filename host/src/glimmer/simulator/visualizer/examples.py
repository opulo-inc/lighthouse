# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from pathlib import Path

from rich import print

from glimmer.pnp._test_helpers import load_reference_placements
from glimmer.pnp.board_posed_placements import BoardPosedPlacements
from glimmer.simulator.state import Board, BoardState, Part, PartState

from .visualizer import Visualizer


def render_datum_board_example():
    v = Visualizer()
    v.state.set_xy(v.state.datum_board_position)
    v.state.top_camera.pixels_per_mm = 30

    rendered = v.render_top()

    save_as = Path("datum-board.png")
    rendered.save(save_as)
    print(f"saved to {save_as}")


def render_overview_example():
    v = Visualizer()
    v.state.set_xy(v.state.datum_board_position)

    rendered = v.render_overview()

    save_as = Path("overview.png")
    rendered.save(save_as)
    print(f"saved to {save_as}")


def render_nozzle_example():
    v = Visualizer()
    v.state.set_left_nozzle_position(v.state.bottom_camera.position())

    rendered = v.render_bottom()

    save_as = Path("nozzle.png")
    rendered.save(save_as)
    print(f"saved to {save_as}")


def render_nozzle_with_part_example():
    v = Visualizer()
    v.state.set_left_nozzle_position(v.state.bottom_camera.position())
    v.state.left_nozzle.set_part("SOT-223")
    v.state.a_axis = 20

    rendered = v.render_bottom()

    save_as = Path("nozzle-with-part.png")
    rendered.save(save_as)
    print(f"saved to {save_as}")


def render_board_example():
    v = Visualizer()
    v.state.boards.append(
        BoardState(
            board=Board.load("ftp"),
            position=(250, 200),
            rotation=15,
        )
    )

    rendered = v.render_board()

    save_as = Path("board.png")
    rendered.save(save_as)
    print(f"saved to {save_as}")


def render_part_top_example():
    v = Visualizer()
    v.state.set_xy(v.state.datum_board_position)
    v.state.top_camera.pixels_per_mm = 30
    v.state.parts.append(
        PartState(
            part=Part.load("TQFP-64_7x7mm_P0.4mm"),
            position=v.state.datum_board_position,
            rotation=45,
        )
    )

    rendered = v.render_top()

    save_as = Path("part-top.png")
    rendered.save(save_as)
    print(f"saved to {save_as}")


def render_multiview_example():
    v = Visualizer()
    v.state.set_left_nozzle_position(v.state.bottom_camera.position())
    v.state.boards.append(
        BoardState(
            board=Board.load("ftp"),
            position=(220, 210),
            rotation=15,
        )
    )

    rendered = v.render_multiview()

    save_as = Path("multiview.png")
    rendered.save(save_as)
    print(f"saved to {save_as}")


def render_board_with_parts_example():
    v = Visualizer()
    board = BoardState(
        board=Board.load("ftp"),
        position=(250, 200),
        rotation=15,
    )
    v.state.boards.append(board)
    board_pose = board.pose()

    placements = load_reference_placements()
    posed_placements = BoardPosedPlacements(board_pose=board_pose, placements=placements)

    for placement in posed_placements:
        if placement.info.reference.startswith("FID"):
            continue
        v.state.parts.append(
            PartState(
                part=Part.load(placement.info.package),
                position=placement.world_position(),
                rotation=placement.world_rotation(),
            )
        )

    rendered = v.render_board()

    save_as = Path("board-with-parts.png")
    rendered.save(save_as)
    print(f"saved to {save_as}")


def render_profile_example():
    v = Visualizer()
    v.state.set_left_nozzle_position(v.state.datum_board_position)
    v.state.z_axis = v.state.safe_z() - 20
    v.state.parts.append(
        PartState(
            part=Part.load("TQFP-64_7x7mm_P0.4mm"),
            position=v.state.datum_board_position,
            z=v.state.workplane_z + 1.1,
            rotation=45,
        )
    )
    v.state.left_nozzle.set_part("SOT-223")
    v.state.a_axis = 20

    rendered = v.render(view="profile")

    save_as = Path("profile.png")
    rendered.save(save_as)
    print(f"saved to {save_as}")


def main():
    render_datum_board_example()
    render_overview_example()
    render_nozzle_example()
    render_nozzle_with_part_example()
    render_part_top_example()
    render_board_example()
    render_multiview_example()
    render_board_with_parts_example()
    render_profile_example()


if __name__ == "__main__":
    main()
