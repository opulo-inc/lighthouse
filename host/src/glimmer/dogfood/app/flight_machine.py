# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.geometry import Vec3
from glimmer.common.result import Err, Ok, unwrap
from glimmer.dogfood.app import feeders, flight, job
from glimmer.pnp import PickAndPlace
from glimmer.pnp.errors import DetectionError, PickAndPlaceError
from glimmer.pnp.vision.part_detection import PartDetector


@dataclass(kw_only=True, slots=True, frozen=True)
class Machine(flight.IMachine):
    feeders: feeders.IFeederService
    pnp: PickAndPlace

    @override
    def feeder_name_for_part(self, part_info):
        result = self.feeders.get_ready_feeder_for_part(part_info.name)
        # NOTE: Using unwrap here because this should only ever be called on parts that are known to be feedable.
        return unwrap(result).name

    @override
    def feed(self, part):
        return self.feeders.feed_part(part.name)

    @override
    def pick(self, part, pick_position):
        try:
            self.pnp.pick_part(part.nozzle, *pick_position)
            return Ok(None)
        except PickAndPlaceError as err:
            return Err(
                flight.PickError(
                    message=f"Machine error: {err!s}",
                    error=err,
                    reason=flight.PickFailedReason.MACHINE,
                )
            )

    @override
    def clear_pick(self, part) -> None:
        self.pnp.clear_part(part.nozzle)
        self.pnp.disable_vacuum(part.nozzle)

    @override
    def move_nozzle(self, nozzle, position):
        self.pnp.move_nozzle_xy(nozzle, x=position.x, y=position.y, safe_z=True)
        self.pnp.move_nozzle_z(nozzle, z=position.z)

    @override
    def visual_align(
        self,
        part,
        pose,
        detection_options,
    ):
        detector = PartDetector(
            part_diameter_mm=detection_options.diameter,
            light_sensitivity=detection_options.light_sensitivity,
        )

        initial_rotation = part.rotation_in_tape
        target_rotation = pose.world_rotation

        try:
            result = self.pnp.align_part(
                nozzle=part.nozzle,
                detector=detector,
                initial_rotation=initial_rotation,
                target_rotation=target_rotation,
            )
            nozzle_state = self.pnp.state().nozzles[part.nozzle]

        except (DetectionError, PickAndPlaceError) as err:
            return Err(
                flight.AlignError(
                    message=str(err),
                    error=err,
                    image=err.image if isinstance(err, DetectionError) else None,
                )
            )
        else:
            return Ok(
                flight.AlignedPart(
                    source=flight.AlignedPartSource.VISUAL,
                    offset=nozzle_state.part_offset,
                    rotation=nozzle_state.part_rotation,
                    detection_options=detection_options,
                    image=result.create_chart(),
                )
            )

    @override
    def manual_align(self, part, pose):
        self.pnp.capture_aligned_part_pose(nozzle=part.nozzle)

        nozzle_state = self.pnp.state().nozzles[part.nozzle]

        return Ok(
            flight.AlignedPart(
                source=flight.AlignedPartSource.MANUAL,
                offset=nozzle_state.part_offset,
                rotation=nozzle_state.part_rotation,
            )
        )

    @override
    def place(self, part, pose) -> None:
        # TODO: Check that pnp has the correct part?
        place_xy = pose.world_position
        place_z = self.pnp.settings.workplane_z + part.thickness
        place_xyz = Vec3(place_xy, place_z)

        self.pnp.place_posed_part(part.nozzle, *place_xyz)

    @override
    def discard(self, part: job.Part) -> None:
        self.pnp.discard_part(part.nozzle)
