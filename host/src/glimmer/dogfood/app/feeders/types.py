# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable, Sequence
from copy import replace
from dataclasses import dataclass
from typing import ClassVar, Protocol

from glimmer.common.geometry import Angle, Vec3
from glimmer.common.result import Result
from glimmer.dogfood.app.job import Feeder

from . import errors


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


type InitializeResult = Result[None, errors.FeederError]
type ResolveFeederResult = Result[Feeder, errors.FeederError]
type FeedResult = Result[FeedInfo, errors.FeederError]

# NOTE: There's currently tight coupling between Job's Feeder model and the feeder service, but it might be preferable
# in the future to decouple them. In that case, a new `FeederInfo` type could be introduced in this module that
# contains only the fields necessary for feeding, and Job's Feeder could be converted to that type before being passed
# to the feeder service. For now, this is fine, and we treat the feeder as read-only in the driver implementations to
# make it easier to move to a frozen FeederInfo type if needed.


class IService(Protocol):
    def initialize_all(self, feeders: Iterable[Feeder]) -> Sequence[tuple[Feeder, InitializeResult]]: ...
    def initialize(self, feeder: Feeder) -> InitializeResult: ...
    def feed(self, feeder: Feeder) -> FeedResult: ...


class IDriver(Protocol):
    type: ClassVar[str]
    """The type of feeder this driver controls. This should match the `type` field on feeders that this driver is responsible for."""

    def initialize(self, feeder: Feeder) -> InitializeResult: ...
    def feed(self, feeder: Feeder) -> FeedResult: ...
