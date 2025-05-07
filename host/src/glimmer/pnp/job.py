# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, SupportsFloat

from glimmer.common.geometry import Vec2, Vec2Like, Vec3
from glimmer.common.itertools_ext import first
from glimmer.pnp.board_pose_measurement import BoardPoseMeasurer
from glimmer.pnp.board_posed_placements import BoardPosedPlacements
from glimmer.pnp.placement_info import PlacementInfo
from glimmer.pnp.vision.fiducial_detection import FiducialDetector
from glimmer.pnp.vision.part_detection import PartDetector

from .pnp import PickAndPlace


@dataclass
class Job:
    boards: dict[str, Board] = field(default_factory=dict)
    parts: dict[str, Part] = field(default_factory=dict)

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
    rough_rotation: Vec2Like | None = None

    def fiducials(self) -> list[Placement]:
        return [p for p in self.placements.values() if p.is_fiducial]


@dataclass
class Placement:
    info: PlacementInfo
    part: str | None
    is_enabled: bool = True
    is_fiducial: bool = False


@dataclass
class Part:
    name: str
    thickness: float
    size: Vec2Like | float
    light_sensitivity: float = 0.1

    def diameter(self):
        if isinstance(self.size, SupportsFloat):
            return self.size
        return max(self.size)


def run_job(job: Job, pnp: PickAndPlace, feeder_service: IFeederService):
    # Initialize motion
    pnp.calibrate_xy()
    pnp.calibrate_nozzle_offset(nozzle="left")

    # Triangulate board
    assert len(job.boards) == 1, "only one board at a time at the moment"

    board_info = first(job.boards.values())
    assert board_info.rough_position is not None, "rough position required"

    rough_board_position = Vec2(board_info.rough_position)
    # TODO: Maybe use BoardPosedPlacement with the rough pose (position + rotation) to do this instead of this?
    rough_fiducial_positions = [
        (p.info.reference, Vec2(p.info.position), rough_board_position + Vec2(p.info.position))
        for p in board_info.fiducials()
    ]
    assert len(rough_fiducial_positions) >= 3, "3 or more fiducials required"

    measurer = BoardPoseMeasurer()

    for ref, board_position, rough_position in rough_fiducial_positions:
        # TODO: pull diameter and light sensitivity from job
        detector = FiducialDetector(diameter_mm=1.1, light_sensitivity=0.8)
        seeker = pnp.create_fiducial_seeker(detection_fn=detector, save_timelines=True)

        # TODO: Handle errors here
        measurer.measure_fiducial(
            ref=ref,
            seeker=seeker,
            board_position=board_position,
            approx_world_position=rough_position,
        )

    board_pose = measurer.estimate_board_pose()

    # Pose placements
    placement_infos = {p.info.reference: p.info for p in board_info.placements.values()}
    placement_poses = BoardPosedPlacements(board_pose=board_pose, placements=placement_infos.values())

    # Feed, pick, align, and place items
    for reference, placement in board_info.placements.items():
        if not placement.is_enabled or placement.part is None:
            continue

        part = job.parts.get(placement.part)
        # TODO: Have Job validate this.
        # assert part is not None, f"placement {reference} does not have a valid part {placement.part}"
        if part is None:
            continue

        # Feed
        # TODO: Check for errors
        pick_xyz = feeder_service.feed_part(part.name)

        # Pick
        pnp.pick_part("left", pick_xyz.x, pick_xyz.y, pick_xyz.z)

        # Align
        pose = placement_poses[reference]
        target_rotation = pose.world_rotation()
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
        result.create_timeline_chart().save(f"{reference}.png")

        # Place
        target_position = pose.world_position()
        pnp.place_posed_part(
            "left",
            target_position.x,
            target_position.y,
            pnp.settings.workplane_z,
        )

    # Park the machine
    pnp.move_xy(*pnp.settings.homing_fiducial_position, safe_z=True)


# TODO: The whole feeder stuff should live elsewhere. IFeederService should be a part of `PickAndPlace`.
class IFeederService(Protocol):
    def feed_part(self, part: str) -> Vec3: ...
