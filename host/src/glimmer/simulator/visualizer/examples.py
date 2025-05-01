# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from pathlib import Path

from rich import print

from glimmer.common.geometry import Vec2, Vec3
from glimmer.pnp._test_helpers import load_reference_placements
from glimmer.pnp.board_posed_placements import BoardPosedPlacements
from glimmer.vision.image_grid_chart import ImageGridChart

from .visualizer import Visualizer


def render_datum_board_example():
    v = Visualizer()
    s = v.state
    s.move_to_datum()
    s.top_camera.pixels_per_mm = 30

    rendered = v.render_top()

    save_as = Path("datum-board.png")
    rendered.save(save_as)
    print(f"saved to {save_as}")


def render_overview_example():
    v = Visualizer()
    s = v.state
    s.move_to_datum()

    rendered = v.render_overview()

    save_as = Path("overview.png")
    rendered.save(save_as)
    print(f"saved to {save_as}")


def render_nozzle_example():
    v = Visualizer()
    s = v.state
    s.move_left_to_camera()

    rendered = v.render_bottom()

    save_as = Path("nozzle.png")
    rendered.save(save_as)
    print(f"saved to {save_as}")


def render_nozzle_with_part_example():
    v = Visualizer()
    s = v.state
    s.move_left_to_camera()
    s.move_left_r(20)
    s.left_nozzle.set_part("TQFP-64_7x7mm_P0.4mm")

    rendered = v.render_bottom()

    save_as = Path("nozzle-with-part.png")
    rendered.save(save_as)
    print(f"saved to {save_as}")


def render_board_example():
    v = Visualizer()
    s = v.state
    s.add_board("ftp", position=(250, 200), rotation=15)

    rendered = v.render_board()

    save_as = Path("board.png")
    rendered.save(save_as)
    print(f"saved to {save_as}")


def render_part_top_example():
    v = Visualizer()
    s = v.state
    s.move_to_datum()
    s.top_camera.pixels_per_mm = 30

    s.add_part(
        "TQFP-64_7x7mm_P0.4mm",
        position=s.datum_xy(),
        rotation=45,
    )

    rendered = v.render_top()

    save_as = Path("part-top.png")
    rendered.save(save_as)
    print(f"saved to {save_as}")


def render_multiview_example():
    v = Visualizer()
    s = v.state
    s.move_left_to_camera()
    s.add_board("ftp", (220, 210), 15)

    rendered = v.render_multiview()

    save_as = Path("multiview.png")
    rendered.save(save_as)
    print(f"saved to {save_as}")


def render_board_with_parts_example():
    v = Visualizer()
    s = v.state
    board = s.add_board("ftp", (250, 200), 15)
    board_pose = board.pose()

    placements = load_reference_placements()
    posed_placements = BoardPosedPlacements(board_pose=board_pose, placements=placements)

    for placement in posed_placements:
        if placement.info.reference.startswith("FID"):
            continue
        s.add_part(
            placement.info.package,
            position=placement.world_position(),
            rotation=placement.world_rotation(),
        )

    rendered = v.render_board()

    save_as = Path("board-with-parts.png")
    rendered.save(save_as)
    print(f"saved to {save_as}")


def render_profile_example():
    v = Visualizer()
    s = v.state
    s.move_left_to_datum()
    s.z_axis = s.safe_z() - 20
    s.add_part(
        "TQFP-64_7x7mm_P0.4mm",
        position=s.datum_xy(),
        rotation=45,
    )

    s.left_nozzle.set_part("SOT-223")
    s.move_left_r(20)

    rendered = v.render_profile()

    save_as = Path("profile.png")
    rendered.save(save_as)
    print(f"saved to {save_as}")


def render_grab_and_drop_example():
    v = Visualizer()
    s = v.state
    s.top_camera.pixels_per_mm = 50
    s.move_to_datum()
    s.move_safe_z()
    s.add_part("TQFP-64_7x7mm_P0.4mm", position=Vec2(s.datum_xy()), rotation=45)

    frame_0 = v.render_top()

    s.move_left_to_datum()
    assert s.grab_part(s.left_nozzle) is False

    frame_1 = v.render_profile()

    s.move_left_xyzr(Vec3(s.datum_xy(), s.workplane_z + 1), 0)

    frame_2 = v.render_profile()

    assert s.grab_part(s.left_nozzle) is True

    s.move_safe_z()
    frame_3 = v.render_profile()

    s.move_left_xyzr(Vec3(s.datum_xy(), s.workplane_z + 3), -45)
    s.drop_part(s.left_nozzle)
    s.move_safe_z()

    frame_4 = v.render_profile()

    s.move_to_datum()
    frame_5 = v.render_top()

    chart = ImageGridChart(columns=1, rows=6, cell_size=(2000, 500), cell_have_labels=True)
    chart.draw_cell(0, 0, image=frame_0, label="initial state (top)")
    chart.draw_cell(0, 1, image=frame_1, label="initial state (profile)")
    chart.draw_cell(0, 2, image=frame_2, label="nozzle over part")
    chart.draw_cell(0, 3, image=frame_3, label="part grabbed (profile)")
    chart.draw_cell(0, 4, image=frame_4, label="part dropped (profile)")
    chart.draw_cell(0, 5, image=frame_5, label="part dropped (top)")

    save_as = Path("grab-and-drop.png")
    chart.draw().save(save_as)
    print(f"saved to {save_as}")


def render_grab_and_drop_offsets_example():
    # TODO: This should eventually just be a test case
    frames = {}
    v = Visualizer()
    s = v.state
    s.top_camera.pixels_per_mm = 25

    s.move_to_datum()
    s.move_safe_z()

    part_positions = [s.datum_xy() - Vec2(5 * 7 / 2, 5) + Vec2(n * 5, 0) for n in range(8)]
    part_rotations = [n * 45 for n in range(8)]
    parts_xyr = list(zip(part_positions, part_rotations, strict=True))
    for xy, r in parts_xyr:
        s.add_part("SOT-23", xy, r)

    frames["initial"] = v.render_top()

    # pick up every part dead center and rotate it.
    for xy, r in parts_xyr:
        s.move_left_xyzr(Vec3(xy, s.workplane_z + 1), 0)

        if not s.grab_part(s.left_nozzle):
            print(f"could not grab {xy=!r}")
            v.render_profile().save("failed.png")

        s.move_left_r(-r)
        s.drop_part(s.left_nozzle)

    s.move_to_datum()

    frames["grab, rotate to 0, drop"] = v.render_top()

    # pick up every part dead center and rotate it *back*.
    for xy, r in parts_xyr:
        s.move_left_xyzr(Vec3(xy, s.workplane_z + 1), 0)

        if not s.grab_part(s.left_nozzle):
            print(f"could not grab {xy=!r}")
            v.render_profile().save("failed.png")

        s.move_left_r(r)
        s.drop_part(s.left_nozzle)

    s.move_to_datum()

    frames["grab, rotate back, drop"] = v.render_top()

    # pick up every part off center and drop it.
    for xy, _ in parts_xyr:
        s.move_left_xyzr(Vec3(xy + Vec2(1, 0), s.workplane_z + 1), 0)

        if not s.grab_part(s.left_nozzle):
            print(f"could not grab {xy=!r}")
            v.render_profile().save("failed.png")

        s.drop_part(s.left_nozzle)

    s.move_to_datum()

    frames["grab off center, drop"] = v.render_top()

    # pick up every part off center, rotate it, and drop it.
    for xy, r in parts_xyr:
        s.move_left_xyzr(Vec3(xy + Vec2(1, 0), s.workplane_z + 1), 0)

        if not s.grab_part(s.left_nozzle):
            v.render_profile().save("failed.png")

        s.move_left_r(-r)
        s.drop_part(s.left_nozzle)

    s.move_to_datum()

    frames["grab off center, rotate to 0, drop"] = v.render_top()

    chart = ImageGridChart(columns=1, rows=len(frames), cell_size=(1024, 768), cell_have_labels=True)
    for n, (label, frame) in enumerate(frames.items()):
        chart.draw_cell(0, n, image=frame, label=label)

    save_as = Path("grab-and-drop-offsets.png")
    chart.draw().save(save_as)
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
    render_grab_and_drop_example()
    render_grab_and_drop_offsets_example()


if __name__ == "__main__":
    main()
