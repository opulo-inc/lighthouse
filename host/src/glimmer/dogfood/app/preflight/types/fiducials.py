# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field, replace

from glimmer.common.geometry import Vec2


@dataclass(kw_only=True, frozen=True, slots=True)
class Fiducial:
    name: str
    board_name: str
    board_position: Vec2
    position: Vec2
    options: MeasureFiducialOptions = field(default_factory=lambda: MeasureFiducialOptions())

    def as_pending(self) -> PendingFiducial:
        return PendingFiducial(
            initial=self,
            position=self.position,
            options=self.options,
        )


@dataclass(kw_only=True, frozen=True, slots=True)
class PendingFiducial:
    initial: Fiducial
    position: Vec2
    options: MeasureFiducialOptions

    @property
    def name(self) -> str:
        return self.initial.name

    def with_position(self, position: Vec2) -> PendingFiducial:
        return replace(self, position=position)

    def with_options(self, options: MeasureFiducialOptions) -> PendingFiducial:
        return replace(self, options=options)

    def as_confirmed(self) -> ConfirmedFiducial:
        return ConfirmedFiducial(
            initial=self.initial,
            position=self.position,
            options=self.options,
        )


@dataclass(kw_only=True, frozen=True, slots=True)
class ConfirmedFiducial:
    initial: Fiducial
    position: Vec2
    options: MeasureFiducialOptions

    @property
    def name(self) -> str:
        return self.initial.name


@dataclass(kw_only=True, frozen=True, slots=True)
class MeasureFiducialOptions:
    light_sensitivity: float = 0.5
    diameter: float = 1
    margin: float = 0.25
