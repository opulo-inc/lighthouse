# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.geometry import Vec3
from glimmer.common.result import Err, Ok
from glimmer.dogfood.app import feeders, flight, job
from glimmer.pnp import PickAndPlace
from glimmer.pnp.errors import DetectionError, PickAndPlaceError
from glimmer.pnp.vision.part_detection import PartDetector


@dataclass(kw_only=True, slots=True, frozen=True)
class Machine(flight.IMachine):
    # TODO: Just like in preflight, revisit whether it makes sense for the to be on machine or if it makes more sense to
    # just pass it along with machine to flight.Service.
    feeders: feeders.IService
    pnp: PickAndPlace

    @override
    def feed(self, feeder):
        return self.feeders.feed(feeder)

    @override
    def pick(self, feed_info):
        try:
            self.pnp.pick_part(feed_info.nozzle, *feed_info.pick_position)
            return Ok(
                flight.PickedPart(
                    by=flight.PickedBy.MACHINE,
                    position=feed_info.pick_position,
                )
            )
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
    def set_vacuum_enabled(self, nozzle, *, enabled) -> None:
        if enabled:
            self.pnp.enable_vacuum(nozzle)
        else:
            self.pnp.disable_vacuum(nozzle)

    # TODO: There is a bunch of hacking around pnp's interface here, especially around part aligning. Eventually need
    # to clean this up by improving pnp.
    @property
    def _align_reference(self):
        return Vec3(
            self.pnp.bottom_camera_position(),
            self.pnp.settings.bottom_camera.focal_plane_z,
        )

    def _create_part_pose(self, target: flight.TargetPartPose) -> flight.PartPose:
        reference_position = self._align_reference
        head_position = self.pnp.head_position()
        nozzle_position = self.pnp.nozzle_position(target.nozzle)
        nozzle_rotation = self.pnp.nozzle_rotation(target.nozzle)
        return flight.PartPose(
            target=target,
            reference_position=reference_position,
            nozzle_position=nozzle_position,
            head_position=head_position,
            nozzle_rotation=nozzle_rotation,
        )

    @override
    def align(
        self,
        target,
        detection_options,
    ):
        detector = PartDetector(
            part_diameter_mm=detection_options.diameter,
            light_sensitivity=detection_options.light_sensitivity,
        )

        try:
            result = self.pnp.align_part(
                nozzle=target.nozzle,
                detector=detector,
                initial_rotation=target.initial_rotation,
                target_rotation=target.destination_rotation,
            )
            return Ok(
                flight.MachineAlignedPart(
                    pose=self._create_part_pose(target),
                    detection_options=detection_options,
                    image=result.annotated_image,
                )
            )

        except DetectionError as err:
            return Err(
                flight.MachineAlignError(
                    pose=self._create_part_pose(target),
                    message=str(err),
                    error=err,
                    image=err.annotated_image or err.image,
                )
            )

        except PickAndPlaceError as err:
            return Err(
                flight.MachineAlignError(
                    pose=self._create_part_pose(target),
                    message=str(err),
                    error=err,
                )
            )

    @override
    def get_part_pose(self, target):
        return self._create_part_pose(target)

    @override
    def adjust_part_pose(self, target, offset, rotation):
        adjusted_position = self._align_reference.xy + offset

        self.pnp.move_nozzle_xy(
            nozzle=target.nozzle,
            x=adjusted_position.x,
            y=adjusted_position.y,
            safe_z=False,
        )

        self.pnp.rotate_nozzle(target.nozzle, rotation)

        return self.get_part_pose(target)

    @override
    def place(self, source, destination) -> None:
        nozzle = source.nozzle
        place_xy = destination.world_position
        place_z = self.pnp.settings.workplane_z + source.target.part_thickness
        place_xyz = Vec3(place_xy, place_z)

        assert self.pnp.has_part(nozzle)
        assert self.pnp.nozzle_rotation(nozzle) == source.nozzle_rotation

        self.pnp.set_part_pose(
            nozzle=nozzle,
            offset=source.offset_from_head,
            rotation=source.nozzle_rotation,
        )

        self.pnp.place_posed_part(source.nozzle, *place_xyz)

    @override
    def discard(self, part: job.Part) -> None:
        self.pnp.discard_part(part.nozzle)

    @override
    def park(self) -> None:
        self.pnp.move_safe_z()
        self.pnp.move_xy(*self.pnp.settings.park_position)
