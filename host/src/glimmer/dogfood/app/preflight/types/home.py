# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field, replace

from glimmer.common.geometry import Vec2

from .fiducials import Fiducial, MeasureFiducialOptions, PendingFiducial


@dataclass(kw_only=True, frozen=True, slots=True)
class VisualHome:
    position: Vec2
    options: MeasureFiducialOptions = field(default_factory=MeasureFiducialOptions)

    def as_pending(self) -> PendingVisualHome:
        return PendingVisualHome(
            initial=self,
            position=self.position,
            options=self.options,
        )

    def as_fiducial(self) -> Fiducial:
        return Fiducial(
            name="visual-home",
            board_name="<machine>",
            position=self.position,
            board_position=Vec2(0, 0),
            options=self.options,
        )


@dataclass(kw_only=True, frozen=True, slots=True)
class PendingVisualHome:
    initial: VisualHome
    position: Vec2
    options: MeasureFiducialOptions

    def as_confirmed(self) -> ConfirmedVisualHome:
        return ConfirmedVisualHome(
            initial=self.initial,
            position=self.position,
            options=self.options,
        )

    def with_fiducial(self, fiducial: PendingFiducial) -> PendingVisualHome:
        return replace(
            self,
            position=fiducial.position,
            options=fiducial.options,
        )


@dataclass(kw_only=True, frozen=True, slots=True)
class ConfirmedVisualHome:
    initial: VisualHome
    position: Vec2
    options: MeasureFiducialOptions
