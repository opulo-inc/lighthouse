# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.geometry import Vec3
from glimmer.common.result import Err, Ok, unwrap
from glimmer.dogfood.app import feeders, flight, job, managed_images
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
            return Ok(
                flight.PickedPart(
                    by=flight.PickedBy.MACHINE,
                    position=pick_position,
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

    def _create_aligned_part(
        self,
        part: job.Part,
        *,
        source: flight.AlignedBy,
        options: flight.DetectionOptions | None = None,
        image: managed_images.ImageOrRef | None = None,
    ) -> flight.AlignedPart:
        nozzle_position = self.pnp.nozzle_position(part.nozzle)
        nozzle_rotation = self.pnp.nozzle_rotation(part.nozzle)
        return flight.AlignedPart(
            by=source,
            nozzle=part.nozzle,
            reference=self._align_reference,
            position=Vec3(self.pnp.head_position(), nozzle_position.z),
            rotation=nozzle_rotation,
            detection_options=options,
            image=image,
        )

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

        except DetectionError as err:
            return Err(
                flight.AlignError(
                    message=str(err),
                    error=err,
                    image=err.annotated_image or err.image,
                )
            )
        except PickAndPlaceError as err:
            return Err(
                flight.AlignError(
                    message=str(err),
                    error=err,
                )
            )
        else:
            return Ok(
                self._create_aligned_part(
                    part,
                    source=flight.AlignedBy.MACHINE,
                    options=detection_options,
                    image=result.annotated_image,
                )
            )

    @override
    def start_operator_align(
        self,
        part: job.Part,
    ) -> flight.AlignedPart:
        return self._create_aligned_part(
            part,
            source=flight.AlignedBy.OPERATOR,
        )

    @override
    def move_part(self, part, position, rotation) -> flight.AlignedPart:
        self.pnp.move_xy(x=position.x, y=position.y, safe_z=False)
        self.pnp.rotate_nozzle(part.nozzle, rotation)
        return self._create_aligned_part(
            part,
            source=flight.AlignedBy.OPERATOR,
        )

    @override
    def place(self, part, aligned, pose) -> None:
        nozzle = part.nozzle
        place_xy = pose.world_position
        place_z = self.pnp.settings.workplane_z + part.thickness
        place_xyz = Vec3(place_xy, place_z)

        assert self.pnp.has_part(nozzle)
        assert self.pnp.nozzle_rotation(nozzle) == aligned.rotation

        self.pnp.set_part_pose(
            nozzle=nozzle,
            offset=aligned.offset.xy,
            rotation=aligned.rotation,
        )

        self.pnp.place_posed_part(part.nozzle, *place_xyz)

    @override
    def discard(self, part: job.Part) -> None:
        self.pnp.discard_part(part.nozzle)
