# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from copy import replace
from dataclasses import InitVar, dataclass, field
from typing import Protocol

from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood.app.common.jogger import JoggerXYZ
from glimmer.dogfood.app.common.jogger.robot import IRobotXYZ
from glimmer.dogfood.framework import ChangeNotifier, notify_listeners


@dataclass(frozen=True, slots=True)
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

    def with_offset(self, offset: Vec2):
        position = self.reference_position - offset
        return replace(self, position=position)


class IProvider(Protocol):
    def clear_rotation(self): ...
    def on_confirm(self, confirmed: NozzleXYZ): ...


@dataclass(kw_only=True, slots=True)
class MeasureNozzleXYZWithOperatorWorkflow(ChangeNotifier):
    provider: IProvider

    initial: NozzleXYZ

    pending: NozzleXYZ = field(init=False)
    confirmed: NozzleXYZ | None = field(init=False, default=None)
    robot: InitVar[IRobotXYZ]

    jogger: JoggerXYZ = field(init=False, repr=False)

    def __post_init__(self, robot: IRobotXYZ):
        self.pending = self.initial
        self.jogger = JoggerXYZ(name=f"nozzle:{self.initial.name}:xyz", robot=robot)

    @property
    def name(self) -> str:
        return self.initial.name

    def update_initial_offset(self, offset: Vec2):
        self.initial = self.initial.with_offset(offset)
        self.pending = self.initial

    @notify_listeners
    def start(self):
        self.provider.clear_rotation()
        self.jogger.move(Vec3(self.initial.position), save=True)

    @notify_listeners
    def adjust_position(self, xyz: Vec3):
        self.jogger.move(xyz)
        self.pending = replace(
            self.initial,
            position=self.jogger.position,
        )

    @notify_listeners
    def confirm(self):
        confirmed = self.confirmed = self.pending
        self.provider.on_confirm(confirmed)
