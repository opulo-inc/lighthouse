# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

from glimmer.common import itertools_ext, logging
from glimmer.common.geometry import Angle, Vec2
from glimmer.pnp.board_pose import BoardPose
from glimmer.pnp.placement_pose import PlacementPose

from .config import Config
from .job_config import BoardConfig, FiducialConfig, PartConfig, PlacementConfig
from .job_report import JobReport


@dataclass(kw_only=True)
class Job:
    # TODO: Config should be considered immutable after initialization, but we're currently abusing it a little.
    config: Config
    report: JobReport = field(init=False, repr=False)

    boards: dict[str, Board] = field(default_factory=dict)

    def __post_init__(self):
        self.report = JobReport(config=self.config)

        # NOTE: Boards are created at initialization which means that adding/removing boards from the config won't
        # populate the `self.boards` dictionary automatically.
        self.boards = {config.name: Board(_job=self, config=config) for config in self.config.job.boards.values()}

    @property
    def enabled_boards(self) -> dict[str, Board]:
        return {name: board for name, board in self.boards.items() if board.is_enabled}

    @property
    def enabled_boards_without_measured_pose(self) -> dict[str, Board]:
        return {name: board for name, board in self.enabled_boards.items() if board.measured_pose is None}


@dataclass(kw_only=True)
class Board:
    _job: Job

    config: BoardConfig
    fiducial_measurements: dict[str, FiducialMeasurement] = field(default_factory=dict)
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

    def can_calculate_pose(self) -> bool:
        return len(self.fiducial_measurements) >= 2

    def calculate_pose(self) -> BoardPose:
        if not self.can_calculate_pose():
            msg = "At least 2 fiducial measurements are required to calculate the board pose."
            raise ValueError(msg)

        board_points, world_points = itertools_ext.transpose(
            (m.board_position, m.world_position) for m in self.fiducial_measurements.values()
        )

        logging.info("calculating board pose", board_points=board_points, world_points=world_points)
        # TODO: Check that the board pose makes physical sense - that is, the pose should only describe
        # translation and rotation and a *very* small amount of near-uniform scale. It shouldn't really have any skew
        # or perspective.

        self.measured_pose = BoardPose.create_from_corresponding_points(
            board_points=board_points,
            world_points=world_points,
        )

        return self.measured_pose

    def get_rough_fiducial_pose(self, fiducial_name: str) -> PlacementPose:
        rough_board_pose = self.rough_pose
        fiducial_local_pose = self.get_local_fiducial_pose(fiducial_name)
        return fiducial_local_pose.with_board_pose(board_pose=rough_board_pose)

    def get_local_fiducial_pose(self, fiducial_name: str) -> PlacementPose:
        fiducial = self.config.fiducials[fiducial_name]
        return PlacementPose(
            reference=fiducial.reference,
            local_position=Vec2(fiducial.position),
            local_rotation=Angle(degrees=0),
        )

    def add_fiducial_measurement(self, fiducial_name: str, world_position: Vec2) -> None:
        fiducial = self.config.fiducials[fiducial_name]
        self.fiducial_measurements[fiducial_name] = FiducialMeasurement(
            board_name=self.name,
            fiducial_name=fiducial_name,
            board_position=Vec2(fiducial.position),
            world_position=world_position,
        )

    @property
    def placeable_placements(self) -> dict[str, PlaceablePlacement]:
        return {ref: self.get_placement(ref) for ref in self.placeable_placement_configs}

    @property
    def placeable_placement_configs(self) -> dict[str, PlacementConfig]:
        return {ref: p for ref, p in self.config.placements.items() if p.is_placeable}

    def get_placement(self, placement_reference: str) -> PlaceablePlacement:
        placement_config = self.config.placements[placement_reference]

        assert placement_config.is_enabled, "Placement must be enabled"
        assert placement_config.part is not None, "Placement must have a part defined"

        local_pose = self.get_local_placement_pose(placement_reference)
        part = self._job.config.job.parts[placement_config.part]

        return PlaceablePlacement(
            board_name=self.name,
            config=placement_config,
            part=part,
            pose=local_pose.with_board_pose(board_pose=self.pose),
            local_pose=local_pose,
        )

    def get_local_placement_pose(self, placement_reference: str) -> PlacementPose:
        placement = self.config.placements[placement_reference]
        return PlacementPose(
            reference=placement.reference,
            local_position=Vec2(placement.position),
            local_rotation=Angle(degrees=placement.rotation),
        )


@dataclass(kw_only=True, frozen=True)
class FiducialMeasurement:
    board_name: str
    fiducial_name: str
    board_position: Vec2
    world_position: Vec2


@dataclass(kw_only=True, frozen=True)
class PlaceablePlacement:
    board_name: str
    config: PlacementConfig
    part: PartConfig
    pose: PlacementPose
    local_pose: PlacementPose

    @property
    def reference(self) -> str:
        return self.config.reference
