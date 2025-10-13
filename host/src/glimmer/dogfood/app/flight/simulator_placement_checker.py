# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helper for evaluating Dogfood's work in the simulator.

A general idea here is that this shouldn't have any insight into how the job itself is configured,
represented, or executed. This should treat the whole thing as a black box, and really only focus on
setting up the initial simulator state by adding boards and virtual feeders, and then evaluating observed
placements *after* the job. As such, this *should* contain minimal coupling with the rest of Dogfood.
"""

from __future__ import annotations

import functools
from collections.abc import Generator, Iterable
from dataclasses import dataclass, field
from math import inf
from pathlib import Path
from typing import Any

import numpy as np

import glimmer.simulator as sim
from glimmer.common import colormaps, format_units, resources
from glimmer.common.geometry import Angle, ImageSize, OBBox2, Vec2
from glimmer.common.itertools_ext import first
from glimmer.common.pathlib_ext import PathLikeOrStr
from glimmer.pnp.placement_pose import PlacementPose
from glimmer.simulator.models.board import Board
from glimmer.simulator.models.part_definition import PartDefinition
from glimmer.simulator.shells import configfile_shell
from glimmer.vision import Annotator, VisionImage

type PlacementAndPart = tuple[PlacementPose, str]
type PlacementAndPartIterable = Iterable[PlacementAndPart]


@dataclass(kw_only=True, slots=True)
class SimulatorPlacementChecker:
    simulator: sim.Simulator

    parts: dict[str, sim.PartDefinition] = field(default_factory=dict)
    """mapping of part names to simulated part definition"""

    boards: dict[str, sim.Board] = field(default_factory=dict)
    """mapping of board names to simulated boards"""

    max_positional_error: float = 0.5
    max_rotational_error: float = 5

    @classmethod
    def load(cls, *, simulator: sim.Simulator, path: Path | str):
        tomldata = resources.read_toml(path)
        return cls.create_from_tomldata(simulator=simulator, tomldata=tomldata)

    @classmethod
    def create_from_tomldata(cls, *, simulator: sim.Simulator, tomldata: dict[str, Any]):
        simulator_config = tomldata["simulator"]
        checker_config = tomldata["checker"]

        # Load and apply simulator config
        sim_config = configfile_shell.Config.create_from_tomldata(simulator_config)
        sim_config.apply(simulator, reset_first=True)

        # Create the checker
        checker = cls(simulator=simulator)

        # Add part definitions
        for name, definition in checker_config["parts"].items():
            checker.add_part(name, definition)

        # Add boards
        for name, instance_name in checker_config["boards"].items():
            checker.add_board(name, instance_name)

        return checker

    def add_part(self, name: str, definition: str | PartDefinition):
        self.parts[name] = PartDefinition.create(definition)

    def lookup_part(self, part_name: str | PartDefinition) -> PartDefinition:
        if isinstance(part_name, PartDefinition):
            return part_name

        part_definition = self.parts.get(part_name, part_name)

        return PartDefinition.create(part_definition)

    def add_board(self, name: str, instance_name: str | Board):
        board = instance_name if isinstance(instance_name, Board) else self.simulator.lumen.boards[instance_name]
        self.boards[name] = board

    def render_board(self, board_name: str | None = None, *, render_size: ImageSize = (2000, 2000)) -> VisionImage:
        simulator = self.simulator
        lumen = self.simulator.lumen

        if board_name is None:
            board_name = first(self.boards)

        board = self.boards[board_name]

        # Move the head out of the way
        xy = lumen.xy()
        lumen.move_xy((0, 0))

        board_view = simulator.visualizer.render_board(board=board, render_size=render_size)

        lumen.move_xy(xy)

        return board_view

    def check_board(
        self,
        *,
        board_name: str | None = None,
        placements: PlacementAndPartIterable,
        exclude: Iterable[str] | None = None,
    ) -> CheckBoardResult:
        if board_name is None:
            board_name = first(self.boards)

        board = self.boards[board_name]

        checked = self.check_placements(placements, exclude=exclude)

        board_view = self.render_board(board_name)

        return CheckBoardResult(
            actual_board=board,
            board_view=board_view,
            items={item.name: item for item in checked},
            max_positional_error=self.max_positional_error,
            max_rotational_error=self.max_positional_error,
        )

    def check_placements(
        self,
        placements: PlacementAndPartIterable,
        exclude: Iterable[str] | None = None,
    ) -> Generator[CheckPlacementResult]:
        exclude = set(exclude or [])

        for placement, part in placements:
            if placement.name in exclude:
                continue

            yield self.check_placement(placement=placement, part_definition=part)

    def check_placement(self, *, placement: PlacementPose, part_definition: PartDefinition | str):
        name = placement.name
        part_definition = self.lookup_part(part_definition)

        # TODO: This can fail to find a part even if it was actually placed, such was when it's far off target.
        # This doesn't matter much right now, since at that point we'd consider the part to have failed anyway,
        # but could be something that comes up in the future. This could be replaced by somehow keeping track
        # of the context of a part placed in the simulator, but it's not worth all that for now.
        actual_part = self.simulator.lumen.find_part_by_xy(placement.world_position, tolerance=1e-1)

        return CheckPlacementResult(
            name=name,
            part_definition=part_definition,
            actual_part=actual_part,
            expected_pose=placement,
            max_positional_error=self.max_positional_error,
            max_rotational_error=self.max_rotational_error,
        )


@dataclass
class CheckBoardResult:
    actual_board: sim.Board
    items: dict[str, CheckPlacementResult]
    board_view: VisionImage
    max_positional_error: float
    max_rotational_error: float

    def __post_init__(self):
        self.board_view.timeline.add(annotation=self._create_annotation, label="results")

    @property
    def name(self) -> str:
        return self.actual_board.name

    @property
    def label(self) -> str:
        succeeded = len(list(self.succeeded_items))
        return f"{self.name} error={self.error * 100:0.0f}% succeeded={succeeded}/{len(self.items)}"

    @property
    def summary(self) -> str:
        if self.succeeded:
            return f"{self.label}"
        failed_items = "\n".join(f" - {item.label}" for item in self.failed_items)
        return f"{self.label} failed=\n{failed_items}"

    @property
    def succeeded(self) -> bool:
        return all(item.succeeded for item in self.items.values())

    @property
    def failed(self) -> bool:
        return not self.succeeded

    @property
    def succeeded_items(self):
        yield from (item for item in self.items.values() if item.succeeded)

    @property
    def failed_items(self):
        yield from (item for item in self.items.values() if item.failed)

    @property
    def error(self) -> float:
        return float(np.mean([item.error for item in self.items.values()], dtype=float))

    @property
    def annotated_image(self):
        ann = self.board_view.timeline.last_annotation()
        assert ann is not None
        return ann

    def assert_succeeded(self):
        assert self.succeeded, self.summary

    def summarize_failed_items(self) -> str:
        return "\n".join(item.label for item in self.failed_items)

    def save_images(self, name: PathLikeOrStr = "result.png"):
        self.board_view.save(name)
        self.annotated_image.save(name)

    def _create_annotation(self) -> Annotator:
        ann = Annotator(self.board_view)

        for item in self.items.values():
            item.draw(annotator=ann)

        return ann

    def __bool__(self) -> bool:
        return self.succeeded


@dataclass
class CheckPlacementResult:
    name: str
    actual_part: sim.Part | None
    part_definition: sim.PartDefinition
    expected_pose: PlacementPose
    max_positional_error: float
    max_rotational_error: float

    @property
    def label(self) -> str:
        label = f"{self.name} part={self.part_definition.name} error={self.error * 100:0.0f}%"

        delta_p = self.positional_difference
        delta_r = self.rotational_difference

        if delta_p is None or delta_r is None:
            return f"{label} not found"

        delta_p_part = f"{format_units.mm(delta_p.x)}, {format_units.mm(delta_p.y)}"
        delta_r_part = f"{delta_r.degrees::sh}"

        return f"{label} Δp={delta_p_part} Δr={delta_r_part}"

    @property
    def succeeded(self) -> bool:
        return self.error < 1.0

    @property
    def failed(self) -> bool:
        return not self.succeeded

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
        return (self.expected_pose.world_rotation - self.actual_part.r()).normalize_180()

    @functools.cached_property
    def expected_obb(self) -> OBBox2:
        return OBBox2.create_from_bbox2(self.part_definition.bbox2()).replace(
            center=self.expected_pose.world_position, rotation=self.expected_pose.world_rotation
        )

    def draw(self, annotator: Annotator):
        name = self.name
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
            label=f"{name}\n{error * 100:0.0f}%",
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
            and abs(delta_r.degrees) > max_rotational_error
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

    def __bool__(self) -> bool:
        return self.succeeded
