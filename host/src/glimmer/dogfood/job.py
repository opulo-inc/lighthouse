# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

from glimmer.pnp.board_pose import BoardPose
from glimmer.pnp.board_posed_placements import BoardPosedPlacements
from glimmer.pnp.placement_pose import PlacementPose
from glimmer.pnp.pnp import PickAndPlace
from glimmer.pnp.vision.part_detection import PartDetector

from .job_config import BoardConfig, JobConfig, PlacementConfig
from .photon_feeders import PhotonFeeders


@dataclass
class Job:
    config: JobConfig
    pnp: PickAndPlace
    feeders: PhotonFeeders
    board_poses: dict[str, BoardPose] = field(default_factory=dict)
    save_timelines: bool = False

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
