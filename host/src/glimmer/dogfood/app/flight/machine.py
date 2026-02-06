# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.dogfood.app import feeders, job
from glimmer.pnp.placement_pose import PlacementPose

from .models import AlignedPart, AlignResult, DetectionOptions, PickResult


class IMachine(Protocol):
    def feeder_name_for_part(self, part_info: job.Part) -> str: ...

    def feed(
        self,
        part: job.Part,
    ) -> feeders.FeedResult: ...

    def pick(
        self,
        part: job.Part,
        pick_position: Vec3,
    ) -> PickResult: ...

    def clear_pick(
        self,
        part: job.Part,
    ) -> None: ...

    def move_nozzle(
        self,
        nozzle: str,
        position: Vec3,
    ): ...

    def set_vacuum_enabled(
        self,
        nozzle: str,
        *,
        enabled: bool,
    ) -> None: ...

    def visual_align(
        self,
        part: job.Part,
        pose: PlacementPose,
        detection_options: DetectionOptions,
    ) -> AlignResult: ...

    # TODO: This needs to be named better. It's capturing the current part alignment as-is.
    def start_operator_align(
        self,
        part: job.Part,
    ) -> AlignedPart: ...

    def move_part(
        self,
        part: job.Part,
        position: Vec2,
        rotation: Angle,
    ) -> AlignedPart: ...

    def place(
        self,
        part: job.Part,
        aligned: AlignedPart,
        pose: PlacementPose,
    ) -> None: ...

    def discard(
        self,
        part: job.Part,
    ) -> None: ...
