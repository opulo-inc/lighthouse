# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Helpers for automated backlash measurement.

This is very rudimentary right now- it can measure basic backlash, but it doesn't provide any means of compensating
for it.

Refs:
- https://reprap.org/wiki/Backlash
- https://marlinfw.org/docs/gcode/M425.html
- https://docs.duet3d.com/en/User_manual/Reference/Gcodes#m425-configure-backlash-compensation
"""

from __future__ import annotations

from collections.abc import Callable, Generator, Iterator
from dataclasses import dataclass
from typing import cast

import numpy as np

from glimmer.common import canvas2d, colormaps, logging
from glimmer.common.format_units import mm
from glimmer.common.math import Vec2D
from glimmer.machineio.lumen_motion_controller import LumenMotionController
from glimmer.vision.camera_pose import CameraPose
from glimmer.vision.circles import CameraPosedCircle
from glimmer.vision.fiducial_detection import detect_fiducials
from glimmer.vision.image import VisionImage

from .errors import InvalidStateCalibrationError
from .pnp import PickAndPlace


class BacklashMeasurer:
    def __init__(self, pnp: PickAndPlace, *, save_annotations: bool = False):
        super().__init__()
        self.pnp = pnp
        self.save_annotations = save_annotations
        self._log = logging.bind(prefix="backlash-measurement")

    def step_0_check_state(self):
        if not self.pnp.state().xy_calibrated:
            msg = "must be homed and x/y calibrated"
            raise InvalidStateCalibrationError(msg)

    def step_1_measure_x_backlash(self):
        self.step_0_check_state()

    def measure_xy_backlash_uncompensated(
        self,
        num_moves: int = 10,
        x_distance: int = 10,
        y_distance: int = 10,
    ):
        return self.measure_xy_backlash(
            num_moves=num_moves,
            generate_moves=self.make_random_moves(x_distance, y_distance),
            compensator=self.make_uncompensated_compensator(),
        )

    def measure_xy_backlash_with_one_sided_approach(
        self,
        num_moves: int = 10,
        x_distance: int = 10,
        y_distance: int = 10,
        direction: Vec2D | None = None,
    ):
        if direction is None:
            direction = Vec2D(1, 1)

        return self.measure_xy_backlash(
            num_moves=num_moves,
            generate_moves=self.make_random_moves(x_distance, y_distance),
            compensator=self.make_one_sided_compensator(direction),
        )

    def measure_xy_backlash_with_directional_one_sided_approach(
        self,
        num_moves: int = 10,
        x_distance: int = 10,
        y_distance: int = 10,
        direction: Vec2D | None = None,
    ):
        if direction is None:
            direction = Vec2D(1, 1)

        return self.measure_xy_backlash(
            num_moves=num_moves,
            generate_moves=self.make_random_moves(x_distance, y_distance),
            compensator=self.make_directional_one_sided_compensator(direction),
        )

    def measure_xy_backlash_with_exact_compensation(
        self,
        num_moves: int = 10,
        x_distance: int = 10,
        y_distance: int = 10,
        amount: float = 0.05,
    ):
        return self.measure_xy_backlash(
            num_moves=num_moves,
            generate_moves=self.make_random_moves(x_distance, y_distance),
            compensator=self.make_exact_compensator(amount),
        )

    def make_uncompensated_compensator(self):
        def uncompensated_compensator(x: float, y: float):
            yield x, y

        uncompensated_compensator.__doc__ = "uncompensated()"

        return uncompensated_compensator

    def make_one_sided_compensator(self, direction: Vec2D):
        def one_sided_compensator(x: float, y: float):
            yield x, y
            yield -direction.x, -direction.y
            yield direction.x, direction.y

        one_sided_compensator.__doc__ = f"one_sided({direction.x:0.1g},{direction.y:0.1g})"

        return one_sided_compensator

    def make_directional_one_sided_compensator(self, direction: Vec2D):
        def directional_one_sided_compensator(x, y):
            dx, dy = 0, 0
            if x != 0 and np.sign(x) != np.sign(direction.x):
                dx = direction.x
            if y != 0 and np.sign(y) != np.sign(direction.y):
                dy = direction.y

            if dx == 0 and dy == 0:
                yield x, y
                return

            yield x, y
            yield -dx, -dy
            yield dx, dx

        directional_one_sided_compensator.__doc__ = f"directional_one_sided({direction.x:0.1g},{direction.y:0.1g})"

        return directional_one_sided_compensator

    def make_exact_compensator(self, amount: float):
        """Tries applying a specific amount of backlash compensation when changing directions. This works best with an
        exact measurement of the machine's backlash.

        NOTE: This implemention is incomplete/untested.
        """

        last_axis_directions = [0, 0]

        def exact_compensator(x, y):
            nonlocal last_axis_directions

            if last_axis_directions != [0, 0]:
                if x != 0 and np.sign(x) != last_axis_directions[0]:
                    x += amount * np.sign(x)
                if y != 0 and np.sign(y) != last_axis_directions[1]:
                    y += amount * np.sign(y)

            yield x, y

            last_axis_directions[0] = np.sign(x) or last_axis_directions[0]
            last_axis_directions[1] = np.sign(y) or last_axis_directions[1]

        exact_compensator.__doc__ = f"exact({amount:0.3g})"

        return exact_compensator

    def make_random_moves(self, x_dist: int, y_dist: int):
        rng = np.random.default_rng()

        def gen(moves: int):
            for _ in range(moves):
                yield rng.integers(-x_dist, y_dist), rng.integers(-x_dist, y_dist)

        gen.__doc__ = f"random({x_dist},{y_dist})"

        return gen

    def make_geometric_moves(self, x_dist: float, y_dist: float):
        def one_axis(moves: int, dist: float):
            # Generates a sequence like [80, 47, 27, 16,  9,  5,  3,  2]
            distances = np.flip(np.geomspace(1, dist, num=moves, dtype=int))
            # Combines the sequence with its negative, creates a sequence like [ 80, -80,  47, -47,  27, -27,  16, -16,   9,  -9,   5,  -5,   3, -3,   2,  -2]
            distances = np.transpose((distances, -distances)).flatten().astype(float)
            return distances

        def gen(moves: int):
            xgen = one_axis(moves, x_dist)
            ygen = one_axis(moves, y_dist)
            yield from zip(xgen, ygen, strict=True)

        gen.__doc__ = f"geometric({x_dist},{y_dist})"

        return gen

    def measure_xy_backlash(
        self,
        *,
        num_moves=10,
        generate_moves: Callable[[int], Iterator[tuple[float, float]]],
        compensator: Callable[[float, float], Generator[tuple[float, float]]],
    ):
        pnp = self.pnp
        home = pnp.config.homing_fiducial_location
        results: list[BacklashResultItem] = []

        # Disable any existing compensation
        cast(LumenMotionController, pnp.motion).set_backlash_compensation(enabled=False)

        # To keep things consistent, take the reference fiducial location after approaching the homing fiducial from
        # a known direction.
        pnp.move_xy(*(home - Vec2D(5, 5)))
        pnp.move_xy(*home)
        reference_fiducial, reference_image = self.measure_fiducial(name="ref")
        results.append(
            BacklashResultItem(
                movements=[Vec2D(0, 0)],
                fiducial=reference_fiducial,
            )
        )

        # Take measurements
        for n, (x, y) in enumerate(generate_moves(num_moves)):
            movements = []

            # Move away
            for xy in compensator(x, y):
                pnp.move_xy_relative(*xy)
                movements.append(Vec2D.create(xy))

            # Move back
            for xy in compensator(-x, -y):
                pnp.move_xy_relative(*xy)
                movements.append(Vec2D.create(xy))

            fiducial, _ = self.measure_fiducial(name=f"{n:02d}")

            results.append(
                BacklashResultItem(
                    movements=movements,
                    fiducial=fiducial,
                )
            )

        return BacklashResults(
            items=results,
            num_moves=num_moves,
            move_generator=generate_moves.__doc__ or generate_moves.__name__,
            compensator=compensator.__doc__ or compensator.__name__,
            reference_fiducial=reference_fiducial,
            reference_image=reference_image,
            camera_pose=pnp.config.top_camera.pose(),
        )

        # Summarize TODO: FIX THIS
        results_array = np.array(results)
        mean = np.mean(results_array)
        std = np.std(results_array, ddof=1)
        pkpk = np.ptp(results_array)

        self._log.info("measured backlash error", mean=mm(mean), std=mm(std), pkpk=mm(pkpk))

        return results_array

    def measure_fiducial(self, name: str = "", settle_time: float = 2) -> tuple[CameraPosedCircle, VisionImage]:
        snapshot = self.pnp.take_snapshot("top", settle_time=settle_time)
        camera_pose = self.pnp.config.top_camera.pose()

        fids = detect_fiducials(
            snapshot,
            camera_pose=camera_pose,
            diameter_mm=1,
            margin=0.25,
        )

        if self.save_annotations:
            snapshot.last_annotation.save(f"snapshot-backlash-{name}.webp")
            snapshot.last_checkpoint.save(f"snapshot-backlash-{name}.webp")
            snapshot.save(f"snapshot-backlash-{name}.webp")

        if not fids:
            raise RuntimeError()

        return fids[0], snapshot


@dataclass(slots=True)
class BacklashResultItem:
    movements: list[Vec2D]
    fiducial: CameraPosedCircle


@dataclass(slots=True)
class BacklashResults:
    items: list[BacklashResultItem]
    num_moves: int
    move_generator: str
    compensator: str
    reference_image: VisionImage
    reference_fiducial: CameraPosedCircle
    camera_pose: CameraPose

    def fiducials(self):
        return np.array([item.fiducial.camera for item in self.items], dtype=np.float64)

    def fiducials_ptp(self):
        x, y, r = np.ptp(self.fiducials(), axis=0)
        return x, y, r

    def fiducials_std(self):
        x, y, r = np.std(self.fiducials(), axis=0, ddof=1)
        return x, y, r

    def fiducials_mean(self):
        x, y, r = np.mean(self.fiducials(), axis=0)
        return x, y, r

    def plot_fiducial_spread_chart(self, zoom=5):
        pose = self.camera_pose
        img = self.reference_image.first_checkpoint
        x_mean, y_mean, r_mean = self.fiducials_mean()
        x_ptp, y_ptp, _ = self.fiducials_ptp()
        x_std, y_std, _ = self.fiducials_std()
        w, h = 512, 512

        canvas = canvas2d.Canvas(w, h)
        ctx = canvas.get_context()
        ctx.fill_style = "#000"
        ctx.fill_rect(0, 0, w, h)
        ctx.translate(w / 2, h / 2)
        ctx.scale(zoom, zoom)

        # Draw the reference image as the background
        ctx.global_alpha = 0.2
        ctx.draw_image(img, dx=-img.width / 2, dy=-img.height / 2)
        ctx.global_alpha = 1

        # Setup context transformation to be in *camera* space
        pxmm = pose.mm_to_px(1)
        ctx.scale(pxmm, -pxmm)
        one_px = pose.px_to_mm(1)
        ctx.line_width = one_px * 0.3

        # Draw crosshair
        ctx.stroke_style = "#ff00ff"
        r = r_mean * 3
        ctx.begin_path()
        ctx.move_to(x_mean - r, y_mean)
        ctx.line_to(x_mean + r, y_mean)
        ctx.move_to(x_mean, y_mean - r)
        ctx.line_to(x_mean, y_mean + r)
        ctx.stroke()

        # Draw all of the fiducials
        for n, (x, y, r) in enumerate(self.fiducials()):
            ctx.begin_path()
            ctx.fill_style = ctx.stroke_style = colormaps.nth(colormaps.qualitative_light(), n)
            ctx.circle(x, y, one_px / 2)
            ctx.global_alpha = 0.8
            ctx.fill()
            ctx.global_alpha = 1
            ctx.stroke()
            ctx.begin_path()
            ctx.circle(x, y, r)
            ctx.stroke()

        # Draw summary
        ctx.reset_transform()
        ctx.fill_style = "#fff"
        ctx.font = "14px sans"
        ctx.fill_text(
            f"x mean={mm(x_mean):.2} ptp={mm(x_ptp):.2} std={mm(x_std):.2}\n"
            f"y mean={mm(y_mean):.2} ptp={mm(y_ptp):.2} std={mm(y_std):.2}\n"
            f"{self.compensator}\n"
            f"{self.move_generator}\n",
            10,
            10,
        )

        return canvas.to_image()

    def plot_scatter_chart(self):
        fids = self.fiducials()
        xchart = self._plot_axis_scatter_chart(fids[:, 0], axis="x")
        ychart = self._plot_axis_scatter_chart(fids[:, 0], axis="y")

        canvas = canvas2d.Canvas(xchart.width, xchart.height + ychart.height)
        ctx = canvas.get_context()
        ctx.draw_image(xchart)
        ctx.draw_image(ychart, dy=xchart.height)

        return canvas.to_image()

    def _plot_axis_scatter_chart(self, array, axis: str = ""):
        w, h = 1000, 500
        canvas = canvas2d.Canvas(w, h)
        ctx = canvas.get_context()
        ctx.fill_style = "#000"
        ctx.fill_rect(0, 0, w, h)

        pltmin, pltmax = 0, +0.1
        mark_color = colormaps.nth(colormaps.qualitative_light(), 1)
        maxima_color = colormaps.nth(colormaps.qualitative_light(), 2)
        mean_color = colormaps.nth(colormaps.qualitative_light(), 6)
        std_color = colormaps.nth(colormaps.qualitative_light(), 4)

        absdx = np.abs(array)
        maxdx = np.max(absdx)
        mindx = np.min(absdx)
        meandx = np.mean(absdx)
        ptpdx = np.ptp(absdx)
        stddx = np.std(absdx, ddof=1)

        def mapv(v: float) -> float:
            norm = (v - pltmin) / (pltmax - pltmin)
            return h - (100 + (norm * (h - 200)))

        ctx.line_width = 2
        ctx.stroke_style = "#fff"
        ctx.begin_path()
        ctx.move_to(0, mapv(pltmax))
        ctx.line_to(w, mapv(pltmax))
        ctx.move_to(0, mapv(pltmin))
        ctx.line_to(w, mapv(pltmin))
        ctx.stroke()
        ctx.stroke_style = maxima_color
        ctx.begin_path()
        ctx.move_to(0, mapv(mindx))
        ctx.line_to(w, mapv(mindx))
        ctx.move_to(0, mapv(maxdx))
        ctx.line_to(w, mapv(maxdx))
        ctx.stroke()
        ctx.stroke_style = mean_color
        ctx.begin_path()
        ctx.move_to(0, mapv(meandx))
        ctx.line_to(w, mapv(meandx))
        ctx.stroke()
        ctx.stroke_style = std_color
        ctx.begin_path()
        ctx.move_to(0, mapv(meandx + stddx / 2))
        ctx.line_to(w, mapv(meandx + stddx / 2))
        ctx.move_to(0, mapv(meandx - stddx / 2))
        ctx.line_to(w, mapv(meandx - stddx / 2))
        ctx.stroke()

        xy = np.stack(
            (
                np.linspace(10, w - 10, absdx.size),
                [mapv(v) for v in absdx],
            ),
            axis=-1,
        )

        ctx.line_width = 1
        ctx.stroke_style = "#000"
        ctx.fill_style = mark_color
        ctx.begin_path()
        for x, y in xy:
            ctx.circle(x, y, h / 100)
        ctx.fill()
        ctx.stroke()

        ctx.fill_style = "#fff"
        ctx.fill_text(
            f"axis={axis}\nchart={mm(pltmax)}\n{self.compensator}\n{self.move_generator}\n",
            5,
            5,
        )
        ctx.fill_text(f"mean={mm(meandx):.1}\nstd={mm(stddx):.1}\nptp={mm(ptpdx):.1}\n", 200, 5)

        return canvas


def _main():
    from glimmer.leash import Lumen

    lumen = Lumen()

    with lumen:
        pnp = lumen.pnp

        pnp.calibrate_xy()

        bm = BacklashMeasurer(pnp, save_annotations=True)

        result = bm.measure_xy_backlash_uncompensated()
        result.plot_fiducial_spread_chart().save("backlash-spread.webp")
        result.plot_scatter_chart().save("backlash-scatter.webp")


if __name__ == "__main__":
    _main()
