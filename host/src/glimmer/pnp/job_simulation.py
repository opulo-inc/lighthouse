# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/
# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import functools
from dataclasses import dataclass
from math import inf

import numpy as np

from glimmer.common import colormaps
from glimmer.common.geometry import Angle, Vec2
from glimmer.common.geometry.obbox2 import OBBox2
from glimmer.pnp.placement_pose import PlacementPose
from glimmer.simulator import Simulator
from glimmer.simulator.models.board import BoardModel
from glimmer.simulator.models.part import PartInfo, PartModel
from glimmer.vision.annotation import Annotator
from glimmer.vision.image import VisionImage
from glimmer.vision.timeline import Annotation

from .board_posed_placements import BoardPosedPlacements
from .job import Board, Job, Placement


def check_placements(
    *,
    simulator: Simulator,
    job: Job,
    job_parts_to_simulator_parts: dict[str, PartInfo],
    expected_board: Board,
    actual_board: BoardModel,
    # TODO: Figure out better values for these.
    max_positional_error=0.5,
    max_rotational_error=5,
) -> CheckPlacementsResult:
    lumen = simulator.lumen

    # TODO: Check actual board pose vs expected pose?

    expected_placements: list[Placement] = [
        # TODO: Move this into Job/Board
        p
        for p in expected_board.placements.values()
        if p.is_enabled and not p.is_fiducial
    ]

    expected_poses = BoardPosedPlacements(
        board_pose=actual_board.pose(),
        placements=[p.info for p in expected_placements],
    )

    items = {}

    for expected_placement in expected_placements:
        reference = expected_placement.info.reference
        expected_pose = expected_poses[reference]

        if expected_placement.part is None:
            continue

        expected_part = job_parts_to_simulator_parts[expected_placement.part]

        actual_part = lumen.find_part_by_xy(expected_pose.world_position(), tolerance=1e-1)

        items[expected_pose.info.reference] = CheckPlacementsResultItem(
            expected_placement=expected_placement,
            expected_part=expected_part,
            actual_part=actual_part,
            expected_pose=expected_pose,
            max_positional_error=max_positional_error,
            max_rotational_error=max_rotational_error,
        )

    lumen.move_to_datum()
    board_view = simulator.visualizer.render_board(board=actual_board, render_size=(2000, 2000))

    return CheckPlacementsResult(
        job=job,
        expected_board=expected_board,
        actual_board=actual_board,
        board_view=board_view,
        items=items,
    )


@dataclass
class CheckPlacementsResult:
    job: Job
    expected_board: Board
    actual_board: BoardModel
    items: dict[str, CheckPlacementsResultItem]

    board_view: VisionImage

    max_positional_error: float = 0.5
    max_rotational_error: float = 5

    def assert_self(self):
        for reference, item in self.items.items():
            assert item.error < 1.0, f"{reference} total error {item.error:0.2f} should be less than 1.0"

    def create_annotations(self) -> Annotation:
        key = "result"
        if (ann := self.board_view.timeline.get_annotation(key)) is not None:
            return ann

        ann = Annotator(self.board_view)

        for item in self.items.values():
            item.draw(annotator=ann)

        return self.board_view.timeline.add_annotation(ann, key=key)

    def save_images(self):
        self.board_view.save("board.png")
        self.create_annotations().save("result.png")


@dataclass
class CheckPlacementsResultItem:
    expected_placement: Placement
    expected_part: PartInfo
    actual_part: PartModel | None
    expected_pose: PlacementPose
    max_positional_error: float = 0.5
    max_rotational_error: float = 5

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
        reference = self.expected_placement.info.reference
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
