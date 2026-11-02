# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from glimmer.common.geometry import Vec2, Vec3
from glimmer.pnp import reference_data
from glimmer.simulator.models import StripFeeder
from glimmer.simulator.simulator import Simulator
from glimmer.vision.image_grid_chart import ImageGridChart


def render_datum_board_example():
    sim = Simulator()
    v, m = sim.visualizer, sim.lumen

    m.move_to_datum()
    m.top_camera.pixels_per_mm = 30

    rendered = v.render_top()

    rendered.save("datum-board.png")


def render_overview_example():
    sim = Simulator()
    v, m = sim.visualizer, sim.lumen

    m.move_to_datum()
    m.move_a(20)
    m.move_b(-20)

    rendered = v.render_overview()

    rendered.save("overview.png")


def render_nozzle_example():
    sim = Simulator()
    v, m = sim.visualizer, sim.lumen
    n = m.left_nozzle

    n.move_to_camera()

    rendered = v.render_bottom()

    rendered.save("nozzle.png")


def render_nozzle_with_part_example():
    sim = Simulator()
    v, m = sim.visualizer, sim.lumen
    n = m.left_nozzle

    n.move_to_camera()
    n.move_r(20)
    n.attach_part(definition="R_0603_1608Metric")

    rendered = v.render_bottom()

    rendered.save("nozzle-with-part.png")


def render_board_example():
    sim = Simulator()
    v, m = sim.visualizer, sim.lumen
    v.context.debug_markers_enabled = True

    m.add_board(definition="hydrogen", position=(250, 200), rotation=0)

    rendered = v.render_board()

    rendered.save("board.png")


def render_part_top_example():
    sim = Simulator()
    v, m = sim.visualizer, sim.lumen

    m.move_to_datum()
    m.top_camera.pixels_per_mm = 30

    m.add_part(
        definition="TQFP-64_7x7mm_P0.4mm",
        position=m.datum_xy(),
        rotation=45,
    )

    rendered = v.render_top()

    rendered.save("part-top.png")


def render_multiview_example():
    sim = Simulator()
    v, m = sim.visualizer, sim.lumen
    n = m.left_nozzle

    m.add_board(definition="ftp", position=(220, 210), rotation=15)
    n.move_to_camera()

    rendered = v.render_multiview()

    rendered.save("multiview.png")


def render_board_with_parts_example():
    sim = Simulator()
    v, m = sim.visualizer, sim.lumen

    m.add_board(definition="ftp", position=(250, 200), rotation=15)

    placements = reference_data.create_placement_poses(
        board_pose=reference_data.create_board_pose(),
    )

    packages = {
        "R": "R_0603_1608Metric",
        "D": "LED_0603_1608Metric",
    }

    for placement in placements.values():
        if placement.name.startswith("FID"):
            continue
        m.add_part(
            definition=packages[placement.name[0]],
            position=placement.world_position,
            rotation=placement.world_rotation,
        )

    rendered = v.render_board()

    rendered.save("board-with-parts.png")


def render_profile_example():
    sim = Simulator()
    v, m = sim.visualizer, sim.lumen

    m.add_part(
        definition="TQFP-64_7x7mm_P0.4mm",
        position=m.datum_xy(),
        rotation=45,
    )

    n = sim.lumen.left_nozzle
    n.attach_part(definition="SOT-223")
    n.move_to_datum()
    n.move_z(n.safe_z() - 20)
    n.move_r(20)

    rendered = v.render_profile()

    rendered.save("profile.png")


def render_grab_and_drop_example():
    sim = Simulator()
    v, m = sim.visualizer, sim.lumen
    n = m.left_nozzle

    m.top_camera.pixels_per_mm = 50
    m.move_to_datum()
    m.move_safe_z()
    m.add_part(definition="TQFP-64_7x7mm_P0.4mm", position=Vec2(m.datum_xy()), rotation=45)

    frame_0 = v.render_top()

    n.move_to_datum()

    frame_1 = v.render_profile()

    n.move_xyzr(Vec3(m.datum_xy(), m.workplane_z + 1), 0)

    frame_2 = v.render_profile()

    n.enable_vacuum()

    m.move_safe_z()
    frame_3 = v.render_profile()

    n.move_xyzr(Vec3(m.datum_xy(), m.workplane_z + 3), -45)

    n.disable_vacuum()
    n.move_safe_z()

    frame_4 = v.render_profile()

    m.move_to_datum()
    frame_5 = v.render_top()

    chart = ImageGridChart(columns=1, rows=6, cell_size=(2000, 500), cell_have_labels=True)
    chart.draw_cell(0, 0, image=frame_0, label="initial state (top)")
    chart.draw_cell(0, 1, image=frame_1, label="initial state (profile)")
    chart.draw_cell(0, 2, image=frame_2, label="nozzle over part")
    chart.draw_cell(0, 3, image=frame_3, label="part grabbed (profile)")
    chart.draw_cell(0, 4, image=frame_4, label="part dropped (profile)")
    chart.draw_cell(0, 5, image=frame_5, label="part dropped (top)")

    chart.draw().save("grab-and-drop.png")


def render_strip_feeder_example():
    sim = Simulator()
    v, m = sim.visualizer, sim.lumen

    m.top_camera.pixels_per_mm = 15
    m.move_xy((100, 100))

    m.strip_feeders.add(
        StripFeeder(
            xyz=Vec3(m.xy() - Vec2(10, 0), m.workplane_z),
            rotation=15,
            part="LED_0603_1608Metric",
            minor_step=Vec2(0, -4),
            total=5,
        )
    )

    m.strip_feeders.add(
        StripFeeder(
            mode="tray",
            xyz=Vec3(m.xy() + Vec2(10, 0), m.workplane_z),
            rotation=90,
            part="QFN-12-1EP_3x3mm_P0.5mm_EP1.65x1.65mm",
            minor_step=Vec2(4, 0),
            major_step=Vec2(0, -4),
            total=10,
            stride=5,
        )
    )

    rendered = v.render_top()

    rendered.save("strip-feeder.png")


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
    render_strip_feeder_example()


if __name__ == "__main__":
    main()
