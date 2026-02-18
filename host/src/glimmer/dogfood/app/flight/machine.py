# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.dogfood.app import feeders, job
from glimmer.pnp.placement_pose import PlacementPose

from .models import DetectionOptions, MachineAlignResult, PartPose, PickResult, TargetPartPose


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

    def align(
        self,
        target: TargetPartPose,
        detection_options: DetectionOptions,
    ) -> MachineAlignResult: ...

    def get_part_pose(
        self,
        target: TargetPartPose,
    ) -> PartPose: ...

    def adjust_part_pose(
        self,
        target: TargetPartPose,
        offset: Vec2,
        rotation: Angle,
    ) -> PartPose: ...

    def place(
        self,
        source: PartPose,
        destination: PlacementPose,
    ) -> None: ...

    def discard(
        self,
        part: job.Part,
    ) -> None: ...
