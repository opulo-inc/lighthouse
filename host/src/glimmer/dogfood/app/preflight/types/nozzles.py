# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from copy import replace
from dataclasses import dataclass, field

from glimmer.common.geometry import Vec2, Vec3


@dataclass(kw_only=True, frozen=True, slots=True)
class MeasureNozzleXYOptions:
    light_sensitivity: float = 0.5
    diameter: float = 1


@dataclass(kw_only=True, frozen=True, slots=True)
class NozzleXY:
    name: str
    position: Vec2
    reference_position: Vec2
    options: MeasureNozzleXYOptions = field(default_factory=lambda: MeasureNozzleXYOptions())

    @classmethod
    def create_from_reference_and_offset(cls, *, name: str, reference_position: Vec2, offset: Vec2, **kwargs):
        return cls(
            name=name,
            reference_position=reference_position,
            position=reference_position - offset,
            **kwargs,
        )

    @property
    def offset(self) -> Vec2:
        return self.reference_position - self.position

    def as_pending(self) -> PendingNozzleXY:
        return PendingNozzleXY(
            initial=self,
            position=self.position,
            options=self.options,
        )


@dataclass(kw_only=True, frozen=True, slots=True)
class PendingNozzleXY:
    initial: NozzleXY
    position: Vec2
    options: MeasureNozzleXYOptions

    @property
    def name(self) -> str:
        return self.initial.name

    @property
    def offset(self) -> Vec2:
        return self.initial.reference_position - self.position

    def as_confirmed(self) -> ConfirmedNozzleXY:
        return ConfirmedNozzleXY(
            initial=self.initial,
            position=self.position,
            options=self.options,
        )


@dataclass(kw_only=True, frozen=True, slots=True)
class ConfirmedNozzleXY:
    initial: NozzleXY
    position: Vec2
    options: MeasureNozzleXYOptions

    @property
    def name(self) -> str:
        return self.initial.name

    @property
    def offset(self) -> Vec2:
        return self.initial.reference_position - self.position


@dataclass(kw_only=True, frozen=True, slots=True)
class NozzleXYZ:
    name: str
    position: Vec3
    reference_position: Vec3

    @property
    def offset(self) -> Vec3:
        return self.reference_position - self.position

    @classmethod
    def create_from_reference_and_offset(cls, *, name: str, reference_position: Vec3, offset: Vec2, **kwargs):
        return cls(
            name=name,
            reference_position=reference_position,
            position=reference_position - offset,
            **kwargs,
        )

    def as_pending(self) -> PendingNozzleXYZ:
        return PendingNozzleXYZ(
            initial=self,
            position=self.position,
        )


@dataclass(kw_only=True, frozen=True, slots=True)
class PendingNozzleXYZ:
    initial: NozzleXYZ
    position: Vec3

    @property
    def name(self) -> str:
        return self.initial.name

    @property
    def offset(self) -> Vec3:
        return self.initial.reference_position - self.position

    def with_position(self, position: Vec3):
        return replace(self, position=position)

    def with_offset(self, offset: Vec2):
        position = self.initial.reference_position - offset
        return replace(self, position=position)

    def as_confirmed(self) -> ConfirmedNozzleXYZ:
        return ConfirmedNozzleXYZ(
            initial=self.initial,
            position=self.position,
        )


@dataclass(kw_only=True, frozen=True, slots=True)
class ConfirmedNozzleXYZ:
    initial: NozzleXYZ
    position: Vec3

    @property
    def name(self) -> str:
        return self.initial.name

    @property
    def offset(self) -> Vec3:
        return self.initial.reference_position - self.position
