# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import cast

import numpy as np

from glimmer.common.canvas2d import Canvas
from glimmer.common.geometry import Angle, BBox2, Matrix3, OBBox2, Vec2
from glimmer.common.numpy_ext import Float64Array
from glimmer.common.testing import image_diff
from glimmer.vision.image_grid_chart import ImageGridChart

from .drawing import Drawing, DrawingKw


def create_drawing(w=200, h=200) -> Drawing:
    canvas = Canvas(w, h)
    context = canvas.get_context()
    drawing = Drawing(context)
    return drawing


def check_drawing(drawing: Drawing):
    drawing.context.canvas.save("output.png")
    # NOTE: Higher tolerance since these can vary a bit by platform.
    image_diff.assert_images("auto", drawing.context.canvas, tolerance=100)


STROKE_ONLY = DrawingKw(stroke_color="#f00", thickness=5)
FILL_ONLY = DrawingKw(fill_color="#0f0")
STROKE_AND_FILL = DrawingKw(fill_color="#00f", stroke_color="#0f0", thickness=5)
STROKE_AND_OUTLINE = DrawingKw(stroke_color="#0f0", thickness=5, outline_color="#f0f", outline_thickness=2)
STROKE_FILL_AND_OUTLINE = DrawingKw(
    fill_color="#00f", stroke_color="#0f0", outline_color="#f0f", thickness=5, outline_thickness=2
)
SCALE_10 = DrawingKw(transform=Matrix3.create_scale(10, 10))
SCALE_100 = DrawingKw(transform=Matrix3.create_scale(100, 100))
ROTATE_45 = DrawingKw(transform=Matrix3.create_rotation(45, (100, 100)))


def test_draw_circle():
    drawing = create_drawing()
    drawing.draw_circle(100, 100, 80, **STROKE_ONLY)
    drawing.draw_circle(100, 50, 20, **FILL_ONLY)
    drawing.draw_circle(100, 100, 20, **STROKE_AND_FILL)
    drawing.draw_circle(100, 150, 20, **STROKE_FILL_AND_OUTLINE)
    drawing.draw_circle(1, 1, 0.5, **STROKE_ONLY | SCALE_100)

    check_drawing(drawing)


def test_draw_rect():
    drawing = create_drawing()
    drawing.draw_rect(((10, 10), (90, 90)), **STROKE_ONLY)
    drawing.draw_rect(((110, 10), (190, 90)), **FILL_ONLY)
    drawing.draw_rect(((10, 110), (90, 190)), **STROKE_AND_FILL)
    drawing.draw_rect(((110, 110), (190, 190)), **STROKE_FILL_AND_OUTLINE)
    drawing.draw_rect(((2, 2), (8, 8)), **STROKE_ONLY | SCALE_10)

    check_drawing(drawing)


def test_draw_rotated_rect_options():
    drawing = create_drawing()
    obb = OBBox2((50, 50), (40, 20), 45)
    drawing.draw_rotated_rect(obb, **STROKE_ONLY)
    drawing.draw_rotated_rect(obb.replace(center=(150, 50)), **FILL_ONLY)
    drawing.draw_rotated_rect(obb.replace(center=(50, 150)), **STROKE_AND_FILL)
    drawing.draw_rotated_rect(obb.replace(center=(150, 150)), **STROKE_FILL_AND_OUTLINE)

    obb = OBBox2((5, 5), (2, 0.5), 45)
    drawing.draw_rotated_rect(obb, **STROKE_ONLY | SCALE_10)

    check_drawing(drawing)


def test_draw_rotated_rect_rotations():
    steps = 36
    drawing = create_drawing(50 * steps, 300)
    obb = OBBox2((50, 50), (30, 15), 0)
    kw = DrawingKw(stroke_color="#0f0", thickness=2)

    for step, deg in enumerate(cast(Float64Array, np.linspace(-360, 360, num=steps))):
        rot = Angle(degrees=deg)
        x = 25 + 50 * step
        obb_ = obb.replace(center=(x, 50), rotation=rot)
        drawing.draw_rotated_rect(obb_, **STROKE_ONLY)
        drawing.draw_arrow(obb_.center, obb_.center + obb_.rotation.direction().scale(5), arm_length=3, **kw)
        obb_ = obb.replace(center=(x, 150), rotation=rot).normalize()
        drawing.draw_rotated_rect(obb_, **STROKE_ONLY)
        drawing.draw_arrow(obb_.center, obb_.center + obb_.rotation.direction().scale(5), arm_length=3, **kw)
        obb_ = obb.replace(center=(x, 250), rotation=rot).normalize_45()
        drawing.draw_rotated_rect(obb_, **STROKE_ONLY)
        drawing.draw_arrow(obb_.center, obb_.center + obb_.rotation.direction().scale(5), arm_length=3, **kw)

    check_drawing(drawing)


def _plot_sin(x0, y0, x1, y1, steps):
    x_ = np.linspace(x0, x1, steps)
    y_ = np.sin(np.linspace(-np.pi, +np.pi, steps))
    h = y1 - y0
    h2 = h / 2
    y_ *= h2
    y_ += y0 + h2
    return np.column_stack([x_, y_])


def test_draw_polyline():
    drawing = create_drawing()
    points = _plot_sin(0, 0, drawing.width, drawing.height, 20)
    drawing.draw_polyline(points, **STROKE_ONLY)
    check_drawing(drawing)


def test_draw_polygon():
    drawing = create_drawing()
    points = _plot_sin(10, 10, 90, 90, 20)
    drawing.draw_polygon(points, **STROKE_ONLY)
    points += [100, 0]
    drawing.draw_polygon(points, **FILL_ONLY)
    points += [-100, 100]
    drawing.draw_polygon(points, **STROKE_AND_FILL)
    points += [100, 0]
    drawing.draw_polygon(points, **STROKE_FILL_AND_OUTLINE)
    check_drawing(drawing)


def test_draw_text_options():
    drawing = create_drawing(400, 200)
    font = "bold 30px sans"
    drawing.draw_text(10, 5, "fill", font=font, fill_color="#0f0")
    drawing.draw_text(10, 5 + 35 * 1, "stroke", font=font, stroke_color="#f00", thickness=2)
    drawing.draw_text(
        10,
        5 + 35 * 2,
        "stroke & fill",
        font=font,
        fill_color="#0f0",
        stroke_color="#f00",
        thickness=2,
    )
    drawing.draw_text(
        10,
        5 + 35 * 3,
        "stroke & fill & outline",
        font=font,
        fill_color="#0f0",
        stroke_color="#00f",
        thickness=2,
        outline_color="#f0f",
        outline_thickness=2,
    )
    drawing.draw_text(
        10,
        5 + 35 * 4,
        "fill & outline",
        font=font,
        fill_color="#0f0",
        outline_color="#f0f",
        outline_thickness=3,
    )

    check_drawing(drawing)


def test_draw_text_transformed():
    drawing = create_drawing()
    direction = Vec2(50, 0)

    mt = Matrix3.create_translation(100, 100)

    for deg in np.linspace(0, 360, 8, endpoint=False):
        mr = Matrix3.create_rotation(Angle(degrees=deg))
        m0 = mt @ mr
        drawing.draw_circle(direction.x, direction.y, 3, fill_color="#0f0", transform=m0)
        drawing.draw_text(
            direction.x,
            direction.y,
            f"{deg}",
            fill_color="#0f0",
            transform=m0,
            align="center",
            baseline="top",
            font="bold 16px sans",
        )

    check_drawing(drawing)


def test_draw_text_transformed_stroke_and_outline():
    drawing = create_drawing(400, 200)
    mat = Matrix3.create_scale(10, 10)
    font = "bold 30px sans"
    drawing.draw_text(
        1,
        0.5 + 3.5 * 1,
        "stroke",
        font=font,
        stroke_color="#f00",
        thickness=2,
        transform=mat,
    )
    drawing.draw_text(
        1,
        0.5 + 3.5 * 2,
        "stroke & fill",
        font=font,
        fill_color="#0f0",
        stroke_color="#f00",
        thickness=2,
        transform=mat,
    )
    drawing.draw_text(
        1,
        0.5 + 3.5 * 4,
        "fill & outline",
        font=font,
        outline_color="#f0f",
        outline_thickness=3,
        transform=mat,
    )
    drawing.draw_text(
        1,
        0.5 + 3.5 * 3,
        "stroke & fill & outline",
        font=font,
        fill_color="#0f0",
        stroke_color="#00f",
        thickness=2,
        outline_color="#f0f",
        outline_thickness=2,
        transform=mat,
    )

    check_drawing(drawing)


def test_draw_crosshairs():
    drawing = create_drawing()
    drawing.draw_crosshairs(100, 100, 50, **STROKE_ONLY)
    drawing.draw_crosshairs(100, 100, 50, **STROKE_ONLY | ROTATE_45)
    check_drawing(drawing)


def test_draw_grid():
    chart = ImageGridChart(columns=2, rows=3, cell_size=(200, 200))
    kw = DrawingKw(stroke_color="#f00", thickness=2)

    # Grid center at origin
    drawing = create_drawing()
    drawing.draw_grid((0, 0), spacing=20, **kw)
    chart.draw_cell(0, 0, image=drawing.context.canvas)

    # Grid center negative offset
    drawing = create_drawing()
    drawing.draw_grid((-10, -10), spacing=20, **kw)
    chart.draw_cell(1, 0, image=drawing.context.canvas)

    # Grid center in middle of image
    drawing = create_drawing()
    drawing.draw_grid((100, 100), spacing=20, **kw)
    drawing.draw_circle(100, 100, 3, fill_color="#0f0")
    chart.draw_cell(0, 1, image=drawing.context.canvas)

    # Grid center in random spot
    drawing = create_drawing()
    drawing.draw_grid((15, 41), spacing=50, **kw)
    drawing.draw_circle(15, 41, 3, fill_color="#0f0")
    chart.draw_cell(1, 1, image=drawing.context.canvas)

    # Negative, non-uniform grid center
    drawing = create_drawing()
    drawing.draw_grid((15 - 50, 41 - 50), spacing=50, **kw)
    drawing.draw_circle(15, 41, 3, fill_color="#0f0")
    chart.draw_cell(1, 2, image=drawing.context.canvas)

    # Negative grid center with extents
    drawing = create_drawing()
    extents = BBox2((50, 50), (150, 150))
    drawing.draw_grid((15 - 40, 41 - 40), spacing=20, **kw, extents=extents)
    drawing.draw_rect(extents, stroke_color="#0f0", thickness=1)
    drawing.draw_circle(15, 41, 3, fill_color="#0f0")
    chart.draw_cell(0, 2, image=drawing.context.canvas)

    image_diff.assert_images("auto", chart.canvas)


def test_draw_arrow():
    drawing = create_drawing()
    drawing.draw_arrow((100, 100), (150, 150), 10, **STROKE_ONLY)
    drawing.draw_arrow((100, 100), (50, 50), 20, **STROKE_AND_OUTLINE)
    drawing.draw_arrow((100, 100), (150, 150), 10, **STROKE_ONLY | ROTATE_45)
    check_drawing(drawing)


def test_draw_arrow_transformed():
    drawing = create_drawing()
    m0 = Matrix3.create_rotation(Angle(degrees=45), (100, 100)) @ Matrix3.create_scale(1, -1)
    kw = DrawingKw(transform=m0)

    drawing.draw_arrow((100, -100), (150, -150), 10, **STROKE_ONLY | kw)
    drawing.draw_arrow((100, -100), (50, -50), 20, **STROKE_AND_OUTLINE | kw)

    check_drawing(drawing)


def test_draw_reticle_options():
    drawing = create_drawing()
    drawing.draw_reticle(
        50,
        50,
        radius=20,
        direction=Angle(degrees=0),
        stroke_color="#f00",
        thickness=2,
    )
    drawing.draw_reticle(
        150,
        50,
        radius=20,
        direction=(1, 0),
        stroke_color="#f00",
        thickness=2,
        outline_color="#fff",
        outline_thickness=2,
    )
    drawing.draw_reticle(
        50,
        150,
        radius=10,
        direction=(-1, 0),
        feature_size=3,
        stroke_color="#f00",
        thickness=2,
        outline_color="#fff",
        outline_thickness=1,
    )
    check_drawing(drawing)


def test_draw_reticle_rotations():
    steps = 36
    drawing = create_drawing(50 * steps, 100)

    kw = DrawingKw(stroke_color="#f00", thickness=2)
    for step, deg in enumerate(cast(Float64Array, np.linspace(-360, 360, num=steps))):
        drawing.draw_reticle(25 + 50 * step, 50, radius=10, direction=deg, **kw)

    kw = DrawingKw(stroke_color="#0f0", thickness=2, transform=Matrix3.create_scale(1, -1).translate(0, -100))
    for step, deg in enumerate(cast(Float64Array, np.linspace(-360, 360, num=steps))):
        drawing.draw_reticle(25 + 50 * step, 50, radius=10, direction=deg, **kw)

    check_drawing(drawing)


def test_draw_reticle_transformed():
    drawing = create_drawing()
    drawing.draw_reticle(
        100,
        100,
        30,
        45,
        stroke_color="#f00",
        thickness=2,
    )

    m0 = Matrix3.create_rotation(45, (100, 100)) @ Matrix3.create_scale(10, -10)
    drawing.draw_reticle(
        10,
        -10,
        3,
        45,
        transform=m0,
        stroke_color="#0f0",
        thickness=2,
    )

    check_drawing(drawing)


def test_draw_histogram():
    rng = np.random.default_rng(42)
    hist, _ = np.histogram(rng.random(size=100), bins=10)
    drawing = create_drawing()
    drawing.draw_histogram(hist, colormap="#f00")
    check_drawing(drawing)
