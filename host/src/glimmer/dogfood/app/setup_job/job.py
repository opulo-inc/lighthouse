# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

from glimmer.common.geometry import Angle
from glimmer.dogfood.app.config.job_config import BoardConfig, FiducialConfig, JobConfig, PartConfig, PlacementConfig
from glimmer.pnp.board_pose import BoardPose
from glimmer.pnp.placement_pose import PlacementPose

from .job_report import JobReport


@dataclass(kw_only=True, slots=True)
class Job:
    config: JobConfig
    report: JobReport = field(init=False, repr=False)

    boards: dict[str, Board] = field(init=False, default_factory=dict)

    def __post_init__(self):
        self.report = JobReport(config=self.config)

        # NOTE: Boards are created at initialization which means that adding/removing boards from the config won't
        # populate the `self.boards` dictionary automatically.
        self.boards = {config.name: Board(_job=self, config=config) for config in self.config.boards.values()}

    @property
    def enabled_boards(self) -> dict[str, Board]:
        return {name: board for name, board in self.boards.items() if board.is_enabled}


@dataclass(kw_only=True, slots=True)
class Board:
    _job: Job

    config: BoardConfig
    # TODO: Remove this?
    measured_pose: BoardPose | None = None

    @property
    def name(self) -> str:
        return self.config.name

    @property
    def is_enabled(self) -> bool:
        return self.config.is_enabled

    @property
    def enabled_fiducials(self) -> dict[str, FiducialConfig]:
        return {ref: f for ref, f in self.config.fiducials.items() if f.is_enabled}

    @property
    def rough_pose(self) -> BoardPose:
        assert self.config.rough_position is not None
        assert self.config.rough_rotation is not None
        return BoardPose.create_from_position_and_rotation(
            position=self.config.rough_position, rotation=self.config.rough_rotation
        )

    @property
    def pose(self) -> BoardPose:
        return self.measured_pose if self.measured_pose else self.rough_pose

    def get_rough_fiducial_pose(self, fiducial_name: str) -> PlacementPose:
        rough_board_pose = self.rough_pose
        fiducial_local_pose = self.get_local_fiducial_pose(fiducial_name)
        return fiducial_local_pose.with_board_pose(board_pose=rough_board_pose)

    def get_local_fiducial_pose(self, fiducial_name: str) -> PlacementPose:
        fiducial = self.config.fiducials[fiducial_name]
        return PlacementPose(
            name=fiducial.name,
            local_position=fiducial.position,
            local_rotation=Angle(degrees=0),
        )

    @property
    def placeable_placements(self) -> dict[str, PlaceablePlacement]:
        return {ref: self.get_placement(ref) for ref in self.placeable_placement_configs}

    @property
    def placeable_placement_configs(self) -> dict[str, PlacementConfig]:
        return {ref: p for ref, p in self.config.placements.items() if p.is_placeable}

    def get_placement(self, name: str) -> PlaceablePlacement:
        placement_config = self.config.placements[name]

        assert placement_config.is_enabled, "Placement must be enabled"
        assert placement_config.part is not None, "Placement must have a part defined"

        local_pose = self.get_local_placement_pose(name)
        part = self._job.config.parts[placement_config.part]

        return PlaceablePlacement(
            board_name=self.name,
            config=placement_config,
            part=part,
            pose=local_pose.with_board_pose(board_pose=self.pose),
            local_pose=local_pose,
        )

    def get_local_placement_pose(self, name: str) -> PlacementPose:
        placement = self.config.placements[name]
        return PlacementPose(
            name=placement.name,
            local_position=placement.position,
            local_rotation=placement.rotation,
        )


@dataclass(kw_only=True, frozen=True)
class PlaceablePlacement:
    board_name: str
    config: PlacementConfig
    part: PartConfig
    pose: PlacementPose
    local_pose: PlacementPose

    @property
    def name(self) -> str:
        return self.config.name
