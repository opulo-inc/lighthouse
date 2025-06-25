# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from copy import replace
from dataclasses import dataclass, field
from types import EllipsisType

from glimmer.common.events import Emitter
from glimmer.common.geometry import Angle, AngleOrDegrees, Vec2Like, Vec3, Vec3Like
from glimmer.pnp.pnp import PickAndPlace


class JoggerType(enum.StrEnum):
    head_xy = enum.auto()
    nozzle_xy = enum.auto()
    nozzle_xyz = enum.auto()
    pick_xyz = enum.auto()
    part_xyr = enum.auto()


@dataclass(kw_only=True, frozen=True, slots=True)
class State:
    type: JoggerType
    nozzle: str | None

    xyz: Vec3 = field(default_factory=Vec3.zero)
    r: Angle = field(default_factory=lambda: Angle(degrees=0))

    initial_xyz: Vec3 = field(default_factory=Vec3.zero)
    initial_r: Angle = field(default_factory=lambda: Angle(degrees=0))

    was_jogged: bool = field(default=False)


# TODO: This shares a lot of similarities with the Robot classes, especially if you think of splitting
# this up into specific joggers by type. There may be an opportunity to re-use Robots or combine them.
@dataclass(kw_only=True)
class Jogger:
    pnp: PickAndPlace = field(repr=False)

    state: State = field(repr=True)
    on_state_changed: Emitter[State] = field(init=False, repr=False, default_factory=Emitter)

    @classmethod
    def create(
        cls,
        pnp: PickAndPlace,
        type: JoggerType,
        *,
        nozzle: str | None = None,
        initial_xyz: Vec3Like | EllipsisType = ...,
        initial_r: AngleOrDegrees | EllipsisType = ...,
    ):
        instance = cls(pnp=pnp, state=State(type=type, nozzle=nozzle))
        instance.set_initial_position(initial_xyz, initial_r)
        return instance

    def __post_init__(self):
        self._update_state()

    def update_state(self) -> State:
        return self._update_state()

    def _update_state(self, **changes) -> State:
        xyz, r = self._calculate_position()
        self.state = replace(self.state, xyz=xyz, r=r, **changes)
        self.on_state_changed.fire(self.state)
        return self.state

    def _calculate_position(self):
        pnp = self.pnp
        nozzle = self.state.nozzle or "left"

        match self.state.type:
            case JoggerType.head_xy:
                xy = pnp.head_position()
                z = pnp.nozzle_position(nozzle).z
                xyz = Vec3((*xy, z))
                r = pnp.nozzle_rotation(nozzle)
            case _:
                xyz = pnp.nozzle_position(nozzle)
                r = pnp.nozzle_rotation(nozzle)

        return xyz, r

    def capture_initial_position(self):
        xyz, r = self._calculate_position()
        self._update_state(initial_xyz=xyz, initial_r=r)

    def set_initial_position(self, xyz: Vec3Like | EllipsisType = ..., r: AngleOrDegrees | EllipsisType = ...):
        if xyz is ... or r is ...:
            c_xyz, c_r = self._calculate_position()
            xyz = c_xyz if xyz is ... else xyz
            r = c_r if r is ... else r

        self._update_state(
            initial_xyz=Vec3(xyz),
            initial_r=Angle(degrees=r),
        )

    def set_was_jogged(self):
        self._update_state(was_jogged=True)

    def clear_was_jogged(self):
        self._update_state(was_jogged=False)

    def jog_back_to_initial_position(self):
        match self.state.type:
            case JoggerType.nozzle_xyz | JoggerType.pick_xyz:
                self.jog_xyz(self.state.initial_xyz)
            case JoggerType.nozzle_xy | JoggerType.head_xy:
                self.jog_xy(self.state.initial_xyz.xy)
            case JoggerType.part_xyr:
                self.jog_xyr(self.state.initial_xyz.xy, self.state.initial_r)

    def jog_safe_z(self):
        self.pnp.move_safe_z()
        self._update_state()

    def jog_xy(self, xy: Vec2Like):
        pnp = self.pnp
        nozzle = self.state.nozzle or "left"

        match self.state.type:
            case JoggerType.head_xy:
                pnp.move_xy(*xy, safe_z=True)
            case JoggerType.nozzle_xy | JoggerType.part_xyr:
                pnp.move_nozzle_xy(nozzle, *xy, safe_z=True)
            case JoggerType.nozzle_xyz | JoggerType.pick_xyz:
                pnp.move_nozzle_xy(nozzle, *xy, safe_z=False)

        self._update_state(was_jogged=True)

    def jog_xyz(self, xyz: Vec3Like):
        pnp = self.pnp
        nozzle = self.state.nozzle or "left"
        xyz = Vec3(xyz)

        match self.state.type:
            case JoggerType.nozzle_xyz | JoggerType.pick_xyz:
                pnp.move_nozzle_xy(nozzle, *xyz.xy, safe_z=False)
                pnp.move_nozzle_z(nozzle, xyz.z)
            case _:
                msg = f"can not jog xyz for type {self.state.type}"
                raise ValueError(msg)

        self._update_state(was_jogged=True)

    def jog_xyr(self, xy: Vec2Like, r: AngleOrDegrees):
        pnp = self.pnp
        nozzle = self.state.nozzle or "left"

        match self.state.type:
            case JoggerType.part_xyr:
                pnp.move_nozzle_xy(nozzle, *xy, safe_z=False)
                pnp.rotate_nozzle(nozzle, r)
            case _:
                msg = f"can not jog xyz for type {self.state.type}"
                raise ValueError(msg)

        self._update_state(was_jogged=True)
