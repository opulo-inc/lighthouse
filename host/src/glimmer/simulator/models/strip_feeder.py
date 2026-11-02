# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Simulates strip & tray feeders"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal

from glimmer.common import logging
from glimmer.common.geometry import Angle, AngleOrDegrees, Vec3
from glimmer.common.geometry.vec2 import Vec2
from glimmer.simulator.models.part_definition import PartDefinition

type SpawnPartFn = Callable[[str | PartDefinition, Vec3, Angle], Any]

log = logging.named("simulator:strip")


@dataclass(kw_only=True, repr=False)
class StripFeeders:
    spawn_part_: SpawnPartFn | None = field(default=None, repr=False)

    feeders: list[StripFeeder] = field(default_factory=list)

    def reset(self, *, _log: bool = True):
        self.feeders.clear()
        if _log:
            log.info("all feeders reset")

    def add(self, feeder: StripFeeder):
        self.feeders.append(feeder)
        feeder.spawn_parts(self)

    def spawn_part(self, part: str | PartDefinition, xyz: Vec3, rotation: AngleOrDegrees = 0) -> bool:
        if self.spawn_part_ is None:
            return False
        self.spawn_part_(part, xyz, Angle(degrees=rotation))
        return True


@dataclass(kw_only=True)
class StripFeeder:
    mode: Literal["strip", "tray"] = "strip"

    xyz: Vec3 = Vec3()
    rotation: AngleOrDegrees = 0

    minor_step: Vec2 = Vec2()
    major_step: Vec2 = Vec2()
    stride: int = 0
    total: int = 0

    part: PartDefinition | str | None = None
    part_rotation_in_tape: AngleOrDegrees = 0

    def nth_offset(self, n: int) -> Vec2:
        match self.mode:
            case "strip":
                return self.minor_step.scale(n)
            case "tray":
                column = n % self.stride
                row = n // self.stride
                x_offset = self.minor_step.scale(column)
                y_offset = self.major_step.scale(row)
                return x_offset + y_offset

    def nth_position(self, n: int) -> Vec3:
        return self.xyz + self.nth_offset(n).rotate(self.rotation)

    def spawn_parts(self, parent: StripFeeders):
        if self.part is None:
            log.warn("can not spawn part, none assigned")
            return

        for n in range(self.total):
            parent.spawn_part(
                self.part,
                self.nth_position(n),
                self.rotation,
            )
