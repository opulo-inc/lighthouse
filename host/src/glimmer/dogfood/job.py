# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from glimmer.common.geometry import Vec3
from glimmer.pnp.board_pose import BoardPose
from glimmer.pnp.board_pose_measurement import BoardPoseMeasurer
from glimmer.pnp.board_posed_placements import BoardPosedPlacements
from glimmer.pnp.placement_pose import PlacementPose
from glimmer.pnp.pnp import PickAndPlace
from glimmer.pnp.vision.fiducial_detection import FiducialDetector
from glimmer.pnp.vision.part_detection import PartDetector

from .job_config import BoardConfig, JobConfig, PlacementConfig


# TODO: This should eventually get absorbed into IJobWorkflowActions or whatever when this gets refactored to work more
# like PreflightWorkflow.
class IFeeders(Protocol):
    def feed_part(self, part: str) -> Vec3:
        """Feed a part and return the pick position."""
        ...


@dataclass
class Job:
    config: JobConfig
    pnp: PickAndPlace
    feeders: IFeeders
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
            # TODO: Pull this into PickAndPlace or somewhere else.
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
