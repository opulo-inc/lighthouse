# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, SupportsFloat

from glimmer.common.geometry import AngleOrDegrees, Vec2, Vec2Like, Vec3

from .board_pose import BoardPose
from .board_pose_measurement import BoardPoseMeasurer
from .board_posed_placements import BoardPosedPlacements
from .placement_info import PlacementInfo
from .placement_pose import PlacementPose
from .pnp import PickAndPlace
from .vision.fiducial_detection import FiducialDetector
from .vision.part_detection import PartDetector


# TODO: The whole feeder stuff should live elsewhere. IFeederService should be a part of `PickAndPlace`.
class IFeederService(Protocol):
    def feed_part(self, part: str) -> Vec3: ...


@dataclass
class JobConfig:
    boards: dict[str, BoardConfig] = field(default_factory=dict)
    parts: dict[str, PartConfig] = field(default_factory=dict)

    use_visual_home: bool = True
    use_visual_nozzle_calibration: bool = True

    @classmethod
    def create_from_tomldata(cls, data: dict):
        job = cls()

        for part_data in data.get("parts", []):
            part = PartConfig(**part_data)
            job.parts[part.name] = part

        for board_data in data.get("boards", []):
            placements = {}
            for placement_data in board_data.pop("placements", []):
                placement = PlacementConfig(
                    info=PlacementInfo(
                        reference=placement_data["reference"],
                        value=placement_data["value"],
                        package=placement_data.get("package", ""),
                        position=Vec2(placement_data["position"]),
                        rotation=placement_data["rotation"],
                        side=placement_data.get("side", "top"),
                    ),
                    part=placement_data.get("part"),
                    is_enabled=placement_data.get("is_enabled", True),
                    is_fiducial=placement_data.get("is_fiducial", False),
                )
                placements[placement.info.reference] = placement

            board = BoardConfig(placements=placements, **board_data)
            job.boards[board.name] = board

        return job


@dataclass
class BoardConfig:
    name: str = ""
    placements: dict[str, PlacementConfig] = field(default_factory=dict)
    rough_position: Vec2Like | None = None
    rough_rotation: AngleOrDegrees | None = None

    use_visual_positioning: bool = True

    def fiducials(self) -> list[PlacementConfig]:
        return [p for p in self.placements.values() if p.is_fiducial]

    def rough_pose(self) -> BoardPose:
        assert self.rough_position is not None
        assert self.rough_rotation is not None
        return BoardPose.create_from_position_and_rotation(position=self.rough_position, rotation=self.rough_rotation)

    def placeable_placements(self) -> dict[str, PlacementConfig]:
        return {ref: p for ref, p in self.placements.items() if p.is_placeable()}

    def placeable_infos_and_parts(self) -> list[tuple[str, PlacementInfo]]:
        return [
            (p.part, p.info)
            for p in self.placeable_placements().values()
            if p.part
            is not None  # NOTE: This part isn't strictly required, but the type checker doesn't know part can't be None.
        ]


@dataclass
class PlacementConfig:
    info: PlacementInfo
    part: str | None
    is_enabled: bool = True
    is_fiducial: bool = False

    @property
    def reference(self) -> str:
        return self.info.reference

    def is_placeable(self) -> bool:
        return self.part is not None and self.is_enabled and not self.is_fiducial


@dataclass
class PartConfig:
    name: str
    thickness: float
    size: Vec2Like | float
    light_sensitivity: float = 0.5
    use_visual_align: bool = True

    def diameter(self):
        if isinstance(self.size, SupportsFloat):
            return self.size
        return max(self.size)


@dataclass
class Job:
    config: JobConfig
    pnp: PickAndPlace
    feeders: IFeederService  # TODO: Move this into PickAndPlace
    board_poses: dict[str, BoardPose] = field(default_factory=dict)
    save_timelines: bool = False

    def preflight(self):
        # TODO: Figure out how to have operator-in-the-loop here.

        # Initialize motion
        if self.config.use_visual_home:
            self.pnp.calibrate_xy()

        if self.config.use_visual_nozzle_calibration:
            self.pnp.calibrate_nozzle_offset(nozzle="left")

        # Calibrate board poses
        for board_config in self.config.boards.values():
            self.calibrate_board_pose(board_config)

    def calibrate_board_pose(self, board_config: BoardConfig) -> BoardPose:
        assert board_config.rough_position is not None, "rough position required"

        rough_pose = board_config.rough_pose()

        if not board_config.use_visual_positioning:
            self.board_poses[board_config.name] = rough_pose
            return rough_pose

        fiducials: list[PlacementConfig] = board_config.fiducials()
        assert len(fiducials) >= 3, "3 or more fiducials required"

        rough_fiducial_poses = BoardPosedPlacements(board_pose=rough_pose, placements=[p.info for p in fiducials])

        measurer = BoardPoseMeasurer()

        for fiducial_pose in rough_fiducial_poses:
            # TODO: pull diameter and light sensitivity from job
            detector = FiducialDetector(diameter_mm=1.1, light_sensitivity=0.8)
            seeker = self.pnp.create_fiducial_seeker(detection_fn=detector, save_timelines=self.save_timelines)

            # TODO: Handle errors here
            measurer.measure_fiducial(
                ref=fiducial_pose.info.reference,
                seeker=seeker,
                board_position=fiducial_pose.position,
                approx_world_position=fiducial_pose.world_position(),
            )

        board_pose = measurer.estimate_board_pose()
        self.board_poses[board_config.name] = board_pose
        return board_pose

    def run(self):
        for board_name, board_config in self.config.boards.items():
            board_pose = self.board_poses[board_name]
            self.run_board(board_config=board_config, board_pose=board_pose)

        # Park the machine
        self.pnp.move_xy(*self.pnp.settings.homing_fiducial_position, safe_z=True)

    def run_board(self, board_config: BoardConfig, board_pose: BoardPose):
        placement_configs = board_config.placeable_placements()
        placement_infos = {ref: p.info for ref, p in placement_configs.items()}
        placement_poses = BoardPosedPlacements(board_pose=board_pose, placements=placement_infos)

        for reference, placement_config in placement_configs.items():
            placement_pose = placement_poses[reference]
            self.run_placement(placement_config, placement_pose)

    def run_placement(self, placement_config: PlacementConfig, placement_pose: PlacementPose):
        reference = placement_config.reference
        part_name = placement_config.part
        assert part_name is not None, "placeable_placements() should never return a placement with an unset part"

        # TODO: Handle KeyError here, or check this during preflight.
        part = self.config.parts[part_name]

        target_rotation = placement_pose.world_rotation()
        target_position = placement_pose.world_position()

        # Feed
        # TODO: Check for errors
        pick_xyz = self.feeders.feed_part(part.name)

        # Pick
        self.pnp.pick_part("left", pick_xyz.x, pick_xyz.y, pick_xyz.z)

        # Align
        if part.use_visual_align:
            detector = PartDetector(
                part_diameter_mm=part.diameter(),
                light_sensitivity=part.light_sensitivity,
            )

            # TODO: Check result/errors
            result = self.pnp.align_part(
                nozzle="left",
                detector=detector,
                target_rotation=target_rotation,
            )
            if self.save_timelines:
                result.create_timeline_chart().save(f"{reference}.png")

        else:
            self.pnp.rotate_nozzle(nozzle="left", rotation=target_rotation)
            self.pnp.capture_unaligned_part_pose(nozzle="left")

        # Place
        self.pnp.place_posed_part(
            nozzle="left",
            x=target_position.x,
            y=target_position.y,
            z=self.pnp.settings.workplane_z,
        )
