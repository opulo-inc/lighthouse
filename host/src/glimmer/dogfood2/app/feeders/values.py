# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from glimmer.common.geometry import Vec3
from glimmer.common.result import Result


@dataclass(kw_only=True, frozen=True, slots=True)
class FeederInfo:
    type: str
    name: str
    part_name: str | None
    pick_position: Vec3 | None
    is_enabled: bool
    is_initialized: bool
    is_present: bool

    @property
    def is_ready(self) -> bool:
        return self.is_enabled and self.is_initialized and self.is_present and self.pick_position is not None


@dataclass(kw_only=True, frozen=True, slots=True)
class FedPart:
    feeder_type: str
    feeder_name: str
    part_name: str
    pick_position: Vec3


type FeedResult = Result[FedPart]


class FeederError(Exception):
    pass


class NoFeederForPartError(Exception):
    def __init__(self, part_name: str):
        super().__init__(f"No feeder found for {part_name}")
