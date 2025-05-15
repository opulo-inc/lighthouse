# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helper for setting up, running, and evaluating jobs in the simulator.

A general idea here is that this shouldn't have any insight into how the job itself is configured,
represented, or executed. This should treat the whole thing as a black box, and really only focus on
setting up the initial simulator state by adding boards and virtual feeders, and then evaluating observed
placements *after* the job. As such, this shouldn't import anything from the `job` package.

There are a few bits of information that are shared with the job - the "names" of the boards, parts, and feeders, so
that we can setup the simulator and map part names to simulator parts.
"""

from __future__ import annotations

import functools
from collections.abc import Sequence
from dataclasses import dataclass, field
from math import inf
from typing import Any, cast, override

import numpy as np

import glimmer.simulator as sim
from glimmer.common import colormaps
from glimmer.common.geometry import Angle, AngleOrDegrees, ImageSize, OBBox2, Vec2, Vec2Like, Vec3
from glimmer.common.numpy_ext import Float64Array1D
from glimmer.common.paths import PathLikeOrStr
from glimmer.pnp.board_posed_placements import BoardPosedPlacements
from glimmer.pnp.feeders import IFeeder
from glimmer.pnp.placement_info import PlacementInfo
from glimmer.pnp.placement_pose import PlacementPose
from glimmer.vision import Annotation, Annotator, VisionImage

type JobPartName = str
type JobBoardName = str


@dataclass(kw_only=True)
class JobSimulation:
    simulator: sim.Simulator

    feeder_configs: list[SimulatedFeederConfig] = field(default_factory=list)
    board_configs: list[SimulatedBoardConfig] = field(default_factory=list)

    part_infos: dict[JobPartName, sim.PartInfo] = field(default_factory=dict)
    """mapping of job parts to simulated parts"""

    boards: dict[JobBoardName, sim.Board] = field(default_factory=dict)
    """mapping of simulated boards by job name"""

    feeders: SimpleSimulatedFeeders = field(default_factory=lambda: SimpleSimulatedFeeders())

    max_positional_error: float = 0.5
    max_rotational_error: float = 5

    @classmethod
    def create_from_tomldata(cls, *, simulator: sim.Simulator, tomldata: dict[str, Any]):
        part_infos: dict[JobPartName, sim.PartInfo] = {
            job_part: sim.PartInfo.load(sim_part) for job_part, sim_part in tomldata["parts"].items()
        }
        feeder_configs = [SimulatedFeederConfig(**data) for data in tomldata.get("feeders", [])]
        board_configs = [SimulatedBoardConfig(**data) for data in tomldata.get("boards", [])]

        feeders = SimpleSimulatedFeeders.create(lumen=simulator.lumen, part_infos=part_infos)

        instance = cls(
            simulator=simulator,
            part_infos=part_infos,
            feeder_configs=feeder_configs,
            board_configs=board_configs,
            boards={},
            feeders=feeders,
        )
        return instance

    def setup_simulator(self):
        for config in self.board_configs:
            board = self.simulator.lumen.add_board(
                config.simulator_name,
                position=config.position,
                rotation=config.rotation,
            )
            self.boards[config.job_name] = board

        self.feeders.part_infos = self.part_infos
        for config in self.feeder_configs:
            self.feeders.add_simulated_feeder(config.job_part)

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
        parts_and_placements: Sequence[tuple[sim.PartInfo | JobPartName, PlacementInfo]],
    ) -> CheckPlacementsResult:
        lumen: sim.Lumen = self.simulator.lumen

        if isinstance(board, str):
            board = self.boards[board]

        parts_and_placements_ = [
            (part if isinstance(part, sim.PartInfo) else self.part_infos[part], placement)
            for part, placement in parts_and_placements
        ]

        expected_poses = BoardPosedPlacements(
            board_pose=board.pose(),
            placements=[placement for _, placement in parts_and_placements],
        )

        items = {}

        for part, placement in parts_and_placements_:
            reference = placement.reference
            expected_pose = expected_poses[reference]

            # TODO: This can fail to find a part even if it was actually placed, such was when it's far off target.
            # This doesn't matter much right now, since at that point we'd consider the part to have failed anyway,
            # but could be something that comes up in the future. This could be replaced by somehow keeping track
            # of the context of a part placed in the simulator, but it's not worth all that for now.
            actual_part = lumen.find_part_by_xy(expected_pose.world_position(), tolerance=1e-1)

            items[placement.reference] = CheckPlacementsResultItem(
                placement=placement,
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


@dataclass(kw_only=True)
class SimulatedFeederConfig:
    job_part: JobPartName


@dataclass(kw_only=True)
class SimulatedBoardConfig:
    job_name: JobBoardName
    simulator_name: str
    position: Vec2Like = (0, 0)
    rotation: AngleOrDegrees = 0


@dataclass(kw_only=True)
class SimpleSimulatedFeeders(IFeeder):
    lumen: sim.Lumen | None = None

    part_infos: dict[JobPartName, sim.PartInfo] = field(default_factory=dict)
    """mapping of job parts to simulated parts"""

    pick_positions: dict[JobPartName, Vec2] = field(default_factory=dict)
    """mapping of job parts to pick positions"""

    pick_xy_start: Vec2Like = (50, 50)
    pick_xy_step: Vec2Like = (10, 0)

    @classmethod
    def create(cls, lumen: sim.Lumen, part_infos: dict[JobPartName, sim.PartInfo]):
        inst = cls(lumen=lumen, part_infos=part_infos)
        for job_part in part_infos:
            inst.add_simulated_feeder(job_part)
        return inst

    def add_simulated_feeder(self, job_part: JobPartName):
        pick_xy = Vec2(self.pick_xy_start) + Vec2(self.pick_xy_step).scale(len(self.pick_positions))
        self.pick_positions[job_part] = pick_xy

    @override
    def has_part(self, part: str) -> bool:
        return part in self.pick_positions

    @override
    def feed_part(self, part: str) -> Vec3:
        assert self.lumen is not None
        info = self.part_infos[part]
        pick_xy = self.pick_positions[part]
        xyz = Vec3(pick_xy, self.lumen.workplane_z)
        self.lumen.add_part(info, position=xyz.xy, z_bottom=xyz.z)
        return xyz


@dataclass
class CheckPlacementsResult:
    actual_board: sim.Board
    items: dict[str, CheckPlacementsResultItem]
    board_view: VisionImage
    max_positional_error: float
    max_rotational_error: float

    def assert_self(self):
        for reference, item in self.items.items():
            assert item.error < 1.0, f"{reference} total error {item.error:0.2f} should be less than 1.0"

    def error(self) -> Float64Array1D:
        return cast(Float64Array1D, np.array([item.error for item in self.items.values()], dtype=np.float64))

    def mean_error(self) -> float:
        return float(np.mean(self.error()))

    def create_annotations(self) -> Annotation:
        key = "result"
        if (ann := self.board_view.timeline.get_annotation(key)) is not None:
            return ann

        ann = Annotator(self.board_view)

        for item in self.items.values():
            item.draw(annotator=ann)

        return self.board_view.timeline.add_annotation(ann, key=key)

    def save_images(self, name: PathLikeOrStr = "result.png"):
        self.board_view.save(name)
        self.create_annotations().save(name)


@dataclass
class CheckPlacementsResultItem:
    placement: PlacementInfo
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
        return self.expected_pose.world_position() - self.actual_part.xy()

    @functools.cached_property
    def rotational_difference(self) -> Angle | None:
        if not self.actual_part:
            return None
        return self.expected_pose.world_rotation() - self.actual_part.r()

    @functools.cached_property
    def expected_obb(self) -> OBBox2:
        return OBBox2.create_from_bbox2(self.expected_part.bbox2()).replace(
            center=self.expected_pose.world_position(), rotation=self.expected_pose.world_rotation()
        )

    def draw(self, annotator: Annotator):
        reference = self.placement.reference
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
