# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from dataclasses import dataclass, field
from typing import override

from loglady import Logger

from glimmer.common import logging
from glimmer.common.geometry import Vec3
from glimmer.dogfood.app.common.jogger import pnp_robots
from glimmer.dogfood.app.feeders.photon_feeders import PhotonFeeders
from glimmer.dogfood.framework import Err, Ok
from glimmer.pnp import PickAndPlace
from glimmer.pnp.errors import DetectionError, PickAndPlaceError
from glimmer.pnp.vision.part_detection import PartDetector

from .provider import IPickRobot, IProvider
from .types.placement import ManualPartAlignment


@dataclass
class Provider(IProvider):
    pnp_: PickAndPlace
    feeders_: PhotonFeeders
    log_: Logger = field(init=False, repr=False, default_factory=lambda: logging.bind(prefix="flight-provider"))

    @override
    def feed(self, part_info):
        result = self.feeders_.feed_part(part_info.name)
        return result

    @override
    def pick(self, part_info, pick_xyz):
        self.pnp_.pick_part(part_info.nozzle, *pick_xyz)
        return Ok(None)

    @override
    def visual_align(self, part_info, pose, detection_options):
        detector = PartDetector(
            part_diameter_mm=detection_options.diameter,
            light_sensitivity=detection_options.light_sensitivity,
        )

        initial_rotation = part_info.rotation_in_tape
        target_rotation = pose.world_rotation

        try:
            result = self.pnp_.align_part(
                nozzle=part_info.nozzle,
                detector=detector,
                target_rotation=target_rotation,
                initial_rotation=initial_rotation,
            )
        except DetectionError as err:
            return Err(err)

        except PickAndPlaceError as err:
            return Err(err)

        else:
            return Ok(result)

    @override
    def manual_align(self, part_info, pose):
        self.pnp_.capture_aligned_part_pose(nozzle=part_info.nozzle)

        nozzle = self.pnp_.state().nozzles[part_info.nozzle]

        return Ok(
            ManualPartAlignment(
                offset=nozzle.part_offset,
                rotation=nozzle.part_rotation,
            )
        )

    @override
    def place(self, part_info, pose) -> None:
        xy = pose.world_position
        z = self.pnp_.settings.workplane_z + part_info.thickness
        xyz = Vec3(xy, z)

        self.pnp_.place_posed_part(part_info.nozzle, *xyz)

    @override
    def discard(self, part_info) -> None:
        self.pnp_.discard_part(part_info.nozzle)

    @override
    def create_part_alignment_robot(self, nozzle):
        return pnp_robots.PnPNozzleXYRRobot(pnp=self.pnp_, nozzle=nozzle, safe_z=False)

    @override
    def create_pick_robot(self, nozzle):
        return PickRobot(pnp=self.pnp_, nozzle=nozzle, safe_z=True)

    @override
    def save_pick_xyz(self, feeder_name: str, pick_xyz: Vec3):
        # TODO: This straightforward approach of just overwriting the pick_xyz works for Photon feeders since their
        # pick position is **fixed** (the same between feeds). This won't work for things like strip feeders, where
        # the pick position varies. In the future, this might want to call something like `feeders.update_pick_xyz()`
        # where the feeder implementation can figure out how to interpret it. That way, fixed position feeders can
        # do the simple thing, whereas variable position feeders could use the information to update how it calculates
        # the next pick position.
        self.feeders_.feeders[feeder_name].pick_xyz = pick_xyz


# TODO: Maybe move this into pnp_robots?
class PickRobot(pnp_robots.PnPNozzleXYZRobot, IPickRobot):
    @property
    @override
    def is_vacuum_enabled(self) -> bool:
        return self.pnp.state().nozzles[self.nozzle].is_vacuum_enabled

    @override
    def set_vacuum_enabled(self, *, enabled: bool) -> None:
        if enabled:
            self.pnp.enable_vacuum(self.nozzle)
        else:
            self.pnp.disable_vacuum(self.nozzle)
