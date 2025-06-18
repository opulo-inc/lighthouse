# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helper for evaluating Dogfood's work in the simulator.

A general idea here is that this shouldn't have any insight into how the job itself is configured,
represented, or executed. This should treat the whole thing as a black box, and really only focus on
setting up the initial simulator state by adding boards and virtual feeders, and then evaluating observed
placements *after* the job. As such, this *should* contain minimal coupling with the rest of Dogfood.

There are a few bits of information that are shared with the job - the "names" of the boards, parts, and feeders, so
that we can setup the simulator and map part names to simulator parts.

P.S.: The name `flight simulation` is a cheeky continuation of the metaphor of "preflight" and "flight" phases.
"""

from __future__ import annotations

import functools
from collections.abc import Sequence
from dataclasses import dataclass, field
from math import inf
from pathlib import Path
from typing import Any, cast

import numpy as np

import glimmer.simulator as sim
from glimmer.common import colormaps, resources
from glimmer.common.geometry import Angle, ImageSize, OBBox2, Vec2
from glimmer.common.numpy_ext import Float64Array1D
from glimmer.common.pathlib_ext import PathLikeOrStr
from glimmer.pnp.board_posed_placements import BoardPosedPlacements
from glimmer.pnp.placement_pose import PlacementPose
from glimmer.simulator.shells import configfile_shell
from glimmer.vision import Annotator, VisionImage

type JobPartName = str
type JobBoardName = str


@dataclass(kw_only=True)
class FlightSimulation:
    simulator: sim.Simulator

    part_infos: dict[JobPartName, sim.PartInfo] = field(default_factory=dict)
    """mapping of job parts to simulated parts"""

    boards: dict[JobBoardName, sim.Board] = field(default_factory=dict)
    """mapping of simulated boards by job name"""

    max_positional_error: float = 0.5
    max_rotational_error: float = 5

    @classmethod
    def load(cls, *, simulator: sim.Simulator, path: Path | str):
        tomldata = resources.read_toml(path)
        return cls.create_from_tomldata(simulator=simulator, tomldata=tomldata)

    @classmethod
    def create_from_tomldata(cls, *, simulator: sim.Simulator, tomldata: dict[str, Any]):
        # Load up the part info
        part_infos: dict[JobPartName, sim.PartInfo] = {
            job_part_name: sim.PartInfo.load(sim_part_name)
            for job_part_name, sim_part_name in tomldata["flight"]["parts"].items()
        }

        # Update any feeder configs to use the real part name if they're using job part names. This makes it a little
        # easier to write the config files.
        for feeder in tomldata["simulator"].get("photon_feeders", []):
            if not (part_name := feeder.get("part")):
                continue
            if part_name not in part_infos:
                continue
            feeder["part"] = part_infos[part_name].name

        # Now, load and apply the simulator config.
        sim_config = configfile_shell.Config.create_from_tomldata(tomldata["simulator"])
        configfile_shell.apply_config(simulator, sim_config, reset_first=True)

        # Finally finish loading the flight simulation data. This is done after the simulator config is applied, so
        # that the boards have been created.
        boards = {
            job_board_name: simulator.lumen.boards[index]
            for job_board_name, index in tomldata["flight"].get("boards", {}).items()
        }

        instance = cls(
            simulator=simulator,
            part_infos=part_infos,
            boards=boards,
        )
        return instance

    def render_board(self, board: sim.Board | JobBoardName, render_size: ImageSize = (2000, 2000)) -> VisionImage:
        simulator = self.simulator
        lumen = self.simulator.lumen

        if isinstance(board, str):
            board = self.boards[board]

        # Move the head out of the way
        xy = lumen.xy()
        lumen.move_xy((0, 0))

        board_view = simulator.visualizer.render_board(board=board, render_size=render_size)

        lumen.move_xy(xy)

        return board_view

    def check_board_placements(
        self,
        board: sim.Board | JobBoardName,
        parts_and_poses: Sequence[tuple[sim.PartInfo | JobPartName, PlacementPose]],
    ) -> CheckPlacementsResult:
        lumen: sim.Lumen = self.simulator.lumen

        if isinstance(board, str):
            board = self.boards[board]

        parts_and_poses_ = [
            (part if isinstance(part, sim.PartInfo) else self.part_infos[part], placement)
            for part, placement in parts_and_poses
        ]

        expected_poses = BoardPosedPlacements.create(
            board_pose=board.pose(),
            placement_poses=[placement for _, placement in parts_and_poses],
        )

        items = {}

        for part, placement in parts_and_poses_:
            reference = placement.reference
            expected_pose = expected_poses[reference]

            # TODO: This can fail to find a part even if it was actually placed, such was when it's far off target.
            # This doesn't matter much right now, since at that point we'd consider the part to have failed anyway,
            # but could be something that comes up in the future. This could be replaced by somehow keeping track
            # of the context of a part placed in the simulator, but it's not worth all that for now.
            actual_part = lumen.find_part_by_xy(expected_pose.world_position, tolerance=1e-1)

            items[placement.reference] = CheckPlacementsResultItem(
                reference=placement.reference,
                expected_part=part,
                actual_part=actual_part,
                expected_pose=expected_pose,
                max_positional_error=self.max_positional_error,
                max_rotational_error=self.max_rotational_error,
            )

        board_view = self.render_board(board)

        return CheckPlacementsResult(
            actual_board=board,
            board_view=board_view,
            items=items,
            max_positional_error=self.max_positional_error,
            max_rotational_error=self.max_positional_error,
        )


@dataclass
class CheckPlacementsResult:
    actual_board: sim.Board
    items: dict[str, CheckPlacementsResultItem]
    board_view: VisionImage
    max_positional_error: float
    max_rotational_error: float

    def __post_init__(self):
        self.board_view.timeline.add(annotation=self._create_annotation, label="results")

    def assert_self(self):
        for reference, item in self.items.items():
            assert item.error < 1.0, f"{reference} total error {item.error:0.2f} should be less than 1.0"

    def error(self) -> Float64Array1D:
        return cast(Float64Array1D, np.array([item.error for item in self.items.values()], dtype=np.float64))

    def mean_error(self) -> float:
        return float(np.mean(self.error()))

    def annotated_image(self):
        ann = self.board_view.timeline.last_annotation()
        assert ann is not None
        return ann

    def _create_annotation(self) -> Annotator:
        ann = Annotator(self.board_view)

        for item in self.items.values():
            item.draw(annotator=ann)

        return ann

    def save_images(self, name: PathLikeOrStr = "result.png"):
        self.board_view.save(name)
        self.annotated_image().save(name)


@dataclass
class CheckPlacementsResultItem:
    reference: str
    expected_part: sim.PartInfo
    actual_part: sim.Part | None
    expected_pose: PlacementPose
    max_positional_error: float
    max_rotational_error: float

    @functools.cached_property
    def error(self) -> float:
        # NOTE: total error is squared, making observations further from ideal have higher weight.
        mse = np.mean([self.positional_error, self.rotational_error], dtype=float) ** 2
        return float(np.min([1.0, mse]))

    @functools.cached_property
    def positional_error(self) -> float:
        if (delta_p := self.positional_difference) is None:
            return inf
        return delta_p.magnitude() / self.max_positional_error

    @functools.cached_property
    def rotational_error(self) -> float:
        if (delta_r := self.rotational_difference) is None:
            return inf
        return abs(delta_r.degrees) / self.max_rotational_error

    @functools.cached_property
    def positional_difference(self) -> Vec2 | None:
        if not self.actual_part:
            return None
        return self.expected_pose.world_position - self.actual_part.xy()

    @functools.cached_property
    def rotational_difference(self) -> Angle | None:
        if not self.actual_part:
            return None
        return self.expected_pose.world_rotation - self.actual_part.r()

    @functools.cached_property
    def expected_obb(self) -> OBBox2:
        return OBBox2.create_from_bbox2(self.expected_part.bbox2()).replace(
            center=self.expected_pose.world_position, rotation=self.expected_pose.world_rotation
        )

    def draw(self, annotator: Annotator):
        reference = self.reference
        error = self.error
        expected_obb = self.expected_obb
        actual_xy = self.actual_part.xy() if self.actual_part is not None else None
        actual_r = self.actual_part.r() if self.actual_part is not None else None
        delta_r = self.rotational_difference
        max_rotational_error = self.max_rotational_error

        color = colormaps.normalized(
            colormaps.isoluminant_blue_pink(),
            error,
            clip=True,
        )

        annotator.draw_rotated_rect_marker(
            expected_obb,
            color=color,
            label=f"{reference}\n{error * 100:0.0f}%",
            space="world",
        )

        if actual_xy:
            annotator.draw_crosshairs(
                *actual_xy,
                radius=0.3,
                space="world",
                color=color,
                outline_thickness=annotator.styles.reticle_outline_thickness,
                outline_color=annotator.styles.reticle_outline_color,
                direction=45,
            )

        if (
            actual_xy is not None
            and actual_r is not None
            and delta_r is not None
            and delta_r.degrees > max_rotational_error
        ):
            annotator.draw_rotation_marker(
                position=actual_xy,
                start=actual_r,
                delta=delta_r,
                space="world",
                radius=2,
                color=color,
                draw_extension_lines=False,
            )
