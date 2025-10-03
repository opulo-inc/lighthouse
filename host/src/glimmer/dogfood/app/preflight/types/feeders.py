# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from typing import Literal

from glimmer.common.geometry import Vec3


@dataclass(kw_only=True, frozen=True, slots=True)
class Feeders:
    feeders: Mapping[str, Feeder] = field(default_factory=dict)

    def with_feeders(self, feeders: Iterable[Feeder]):
        return replace(self, feeders={feeder.name: feeder for feeder in feeders})

    def as_pending(self) -> PendingFeeders:
        return PendingFeeders(initial=self)


@dataclass(kw_only=True, frozen=True, slots=True)
class PendingFeeders:
    initial: Feeders
    present_feeders: Mapping[str, PresentFeeder] = field(default_factory=dict)
    confirmed_feeders: Mapping[str, ConfirmedFeeder] = field(default_factory=dict)

    @property
    def has_confirmed_all_feeders(self) -> bool:
        return set(self.confirmed_feeders.keys()) == set(self.initial.feeders.keys())

    def with_feeders_present(self, feeders: Iterable[str]):
        present_feeders = {name: feeder.as_present() for name in feeders if (feeder := self.initial.feeders.get(name))}

        return replace(
            self,
            present_feeders=present_feeders,
            confirmed_feeders={},
        )

    def add_confirmed_feeder(self, feeder: ConfirmedFeeder):
        return replace(
            self,
            confirmed_feeders=dict(self.confirmed_feeders) | {feeder.name: feeder},
        )

    def as_confirmed(self) -> ConfirmedFeeders:
        return ConfirmedFeeders(initial=self.initial, feeders=self.confirmed_feeders)


@dataclass(kw_only=True, frozen=True, slots=True)
class ConfirmedFeeders:
    initial: Feeders
    feeders: Mapping[str, ConfirmedFeeder]


@dataclass(kw_only=True, frozen=True, slots=True)
class Feeder:
    name: str
    nozzle: str
    part: str
    position: Vec3 | None = None

    def as_present(self) -> PresentFeeder:
        return PresentFeeder(
            initial=self,
            position=self.position,
        )


@dataclass(kw_only=True, frozen=True, slots=True)
class PresentFeeder:
    initial: Feeder
    position: Vec3 | None

    @property
    def name(self) -> str:
        return self.initial.name

    @property
    def nozzle(self) -> str:
        return self.initial.nozzle

    def with_position(self, position: Vec3) -> PresentFeeder:
        return replace(self, position=position)

    def as_initial(self) -> Feeder:
        return self.initial

    def as_present(self) -> PresentFeeder:
        return self

    def as_confirmed(self) -> ConfirmedFeeder:
        position = self.position or self.initial.position
        assert position is not None, "position or initial.position must be set"
        return ConfirmedFeeder(
            initial=self.initial,
            position=position,
        )


@dataclass(kw_only=True, frozen=True, slots=True)
class ConfirmedFeeder:
    initial: Feeder
    position: Vec3

    @property
    def name(self) -> str:
        return self.initial.name


@dataclass(slots=True, kw_only=True, frozen=True)
class FeederSummary:
    state: Literal["initial", "present", "confirmed"]
    name: str
    nozzle: str
    part: str
    position: Vec3 | None

    @classmethod
    def create(cls, feeder: Feeder | PresentFeeder | ConfirmedFeeder):
        match feeder:
            case Feeder():
                state = "initial"
                initial = feeder
            case PresentFeeder():
                state = "present"
                initial = feeder.initial
            case ConfirmedFeeder():
                state = "confirmed"
                initial = feeder.initial

        return cls(
            state=state,
            name=feeder.name,
            nozzle=initial.nozzle,
            part=initial.part,
            position=feeder.position or initial.position,
        )
