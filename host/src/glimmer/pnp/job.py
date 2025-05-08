# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, SupportsFloat

from glimmer.common.geometry import AngleOrDegrees, Vec2, Vec2Like, Vec3
from glimmer.common.itertools_ext import first

from .board_pose import BoardPose
from .board_pose_measurement import BoardPoseMeasurer
from .board_posed_placements import BoardPosedPlacements
from .placement_info import PlacementInfo
from .pnp import PickAndPlace
from .vision.fiducial_detection import FiducialDetector
from .vision.part_detection import PartDetector


@dataclass
class Job:
    boards: dict[str, Board] = field(default_factory=dict)
    parts: dict[str, Part] = field(default_factory=dict)

    use_visual_home: bool = True
    use_visual_nozzle_calibration: bool = True

    @classmethod
    def create_from_tomldata(cls, data: dict):
        job = cls()

        for part_data in data.get("parts", []):
            part = Part(**part_data)
            job.parts[part.name] = part

        for board_data in data.get("boards", []):
            placements = {}
            for placement_data in board_data.pop("placements", []):
                placement = Placement(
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

            board = Board(placements=placements, **board_data)
            job.boards[board.name] = board

        return job


@dataclass
class Board:
    name: str = ""
    placements: dict[str, Placement] = field(default_factory=dict)
    rough_position: Vec2Like | None = None
    rough_rotation: AngleOrDegrees | None = None

    use_visual_positioning: bool = True

    def fiducials(self) -> list[Placement]:
        return [p for p in self.placements.values() if p.is_fiducial]

    def rough_pose(self) -> BoardPose:
        assert self.rough_position is not None
        assert self.rough_rotation is not None
        return BoardPose.create_from_position_and_rotation(position=self.rough_position, rotation=self.rough_rotation)

    def placeable_placements(self) -> dict[str, Placement]:
        return {ref: p for ref, p in self.placements.items() if p.is_placeable()}


@dataclass
class Placement:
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
class Part:
    name: str
    thickness: float
    size: Vec2Like | float
    light_sensitivity: float = 0.5
    use_visual_align: bool = True

    def diameter(self):
        if isinstance(self.size, SupportsFloat):
            return self.size
        return max(self.size)


def run_job(*, job: Job, pnp: PickAndPlace, feeders: IFeederService, save_timelines: bool = False):
    # Initialize motion
    if job.use_visual_home:
        pnp.calibrate_xy()

    if job.use_visual_nozzle_calibration:
        pnp.calibrate_nozzle_offset(nozzle="left")

    # Gather info we'll need for the job.
    assert len(job.boards) == 1, "only one board at a time at the moment"
    board_info = first(job.boards.values())
    placement_infos = {p.info.reference: p.info for p in board_info.placements.values()}
    rough_board_pose = board_info.rough_pose()

    # Triangulate board
    # TODO: Make this optional/possible to do ahead of time?

    if not board_info.use_visual_positioning:
        board_pose = rough_board_pose

    else:
        assert board_info.rough_position is not None, "rough position required"

        rough_placement_poses = BoardPosedPlacements(board_pose=rough_board_pose, placements=placement_infos)
        rough_fiducial_positions = {
            p.info.reference: rough_placement_poses[p.info.reference] for p in board_info.fiducials()
        }

        assert len(rough_fiducial_positions) >= 3, "3 or more fiducials required"

        measurer = BoardPoseMeasurer()

        for ref, rough_pose in rough_fiducial_positions.items():
            # TODO: pull diameter and light sensitivity from job
            detector = FiducialDetector(diameter_mm=1.1, light_sensitivity=0.8)
            seeker = pnp.create_fiducial_seeker(detection_fn=detector, save_timelines=save_timelines)

            # TODO: Handle errors here
            measurer.measure_fiducial(
                ref=ref,
                seeker=seeker,
                board_position=rough_pose.position,
                approx_world_position=rough_pose.world_position(),
            )

        board_pose = measurer.estimate_board_pose()

    # Use board pose to get placement poses.
    placement_poses = BoardPosedPlacements(board_pose=board_pose, placements=placement_infos)

    # Feed, pick, align, and place items
    for reference, placement in board_info.placeable_placements().items():
        assert placement.part is not None, "placeable_placements() should never return a placement with an unset part"

        part = job.parts.get(placement.part)
        # TODO: Have Job validate this.
        # assert part is not None, f"placement {reference} does not have a valid part {placement.part}"
        if part is None:
            continue

        pose = placement_poses[reference]
        target_rotation = pose.world_rotation()
        target_position = pose.world_position()

        # Feed
        # TODO: Check for errors
        pick_xyz = feeders.feed_part(part.name)

        # Pick
        pnp.pick_part("left", pick_xyz.x, pick_xyz.y, pick_xyz.z)

        # Align
        if part.use_visual_align:
            detector = PartDetector(
                part_diameter_mm=part.diameter(),
                light_sensitivity=part.light_sensitivity,
            )

            # TODO: Check result/errors
            result = pnp.align_part(
                nozzle="left",
                detector=detector,
                target_rotation=target_rotation,
            )
            if save_timelines:
                result.create_timeline_chart().save(f"{reference}.png")

        else:
            pnp.rotate_nozzle(nozzle="left", rotation=target_rotation)
            pnp.capture_unaligned_part_pose(nozzle="left")

        # Place
        pnp.place_posed_part(
            nozzle="left",
            x=target_position.x,
            y=target_position.y,
            z=pnp.settings.workplane_z,
        )

    # Park the machine
    pnp.move_xy(*pnp.settings.homing_fiducial_position, safe_z=True)


# TODO: The whole feeder stuff should live elsewhere. IFeederService should be a part of `PickAndPlace`.
class IFeederService(Protocol):
    def feed_part(self, part: str) -> Vec3: ...
