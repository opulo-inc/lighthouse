# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import ClassVar, Final

from glimmer.common.geometry import Angle
from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.result import Result
from glimmer.dogfood.app.job import Part

from . import errors

type FeedResult = Result[FeedInfo, Exception | errors.FeederError]


@dataclass(kw_only=True, slots=True, frozen=True)
class FeedInfo:
    feeder_type: str
    feeder_name: str

    part: str
    nozzle: str

    pick_position: Vec3
    """The position that the machine should pick the part from after it has been fed. This may be different from the feeder's
    configured pick position if the feeder's position changes over time, as is the case with strip feeders and similar."""

    initial_rotation: Angle
    """The total initial rotation of the part, calculated from the feeder's rotation and the part's rotation in tape."""

    def with_pick_position(self, pick_position: Vec3) -> FeedInfo:
        return replace(self, pick_position=pick_position)


@dataclass(kw_only=True, slots=True)
class BaseFeeder:
    type: ClassVar[str] = "unknown"

    name: Final[str]
    part: str | None = None
    resolved_part: Part | None = None

    position: Vec3 | None = None
    rotation: Angle = Angle()

    is_enabled: bool = True

    is_configured: bool = False
    """True if this feeder has complete configuration"""

    validation_errors: Mapping[str, str] | None = None
    """Contains information about missing/incorrect configuration"""

    is_confirmed: bool = False
    """True if the operator has checked this feeder"""

    is_exhausted: bool = False
    """True if the feeder has run out of parts"""

    last_feed_result: FeedResult | None = None
    """Contains the last feed result, if any"""

    @property
    def is_ready(self) -> bool:
        """True if this feeder is ready to be used."""
        return self.is_confirmed and self.is_enabled and self.is_configured and not self.is_exhausted

    @property
    def initial_part_rotation(self) -> Angle:
        """The initial rotation of the part as it is fed, calculated from the feeder's rotation and the part's rotation in tape."""
        return self.rotation + self.rotation_in_tape

    @property
    def nozzle(self) -> str:
        if part := self.resolved_part:
            return part.nozzle
        return "left"

    @property
    def rotation_in_tape(self) -> Angle:
        if part := self.resolved_part:
            return part.rotation_in_tape
        return Angle()
