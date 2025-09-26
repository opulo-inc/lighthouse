# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Literal, overload

from loglady import Logger

from glimmer.common import logging
from glimmer.common.dataclasses_ext import reset_fields
from glimmer.common.geometry import (
    Angle,
    AngleOrDegrees,
    Matrix3,
    TupleXYR,
    Vec2,
    Vec2Like,
    Vec3,
    Vec3Like,
)

from .part import Part, PartDefinition

if TYPE_CHECKING:
    from .lumen import Lumen


@dataclass(kw_only=True)
class Nozzle:
    _parent: Lumen = field(repr=False)
    _r: Callable[[], Angle] = field(repr=False)
    _move_r: Callable[[Angle], None] = field(repr=False)
    _z: Callable[[], float] = field(repr=False)
    _move_z: Callable[[float], None] = field(repr=False)

    name: str
    # offset from top camera to nozzle, same as pnp's `NozzleSettings.offset`
    offset: Vec2Like = (0, 0)
    runout_circle: TupleXYR = (0, 0, 0)
    runout_phase: float = 0

    _pump_enabled: bool = False
    _valve_enabled: bool = False
    _pressure: int = 0

    _part: Part | None = None
    _relative_part_pose: Matrix3 = field(init=False, default_factory=Matrix3.create_identity)

    _log: Logger = field(init=False, repr=False)

    def __post_init__(self):
        self._log = logging.bind(prefix=f"simulator:nozzle:{self.name}")

    @classmethod
    def create_left(cls, parent: Lumen, **kwargs):
        return cls(
            _parent=parent,
            _r=parent.a,
            _move_r=parent.move_a,
            _z=parent.z,
            _move_z=parent.move_z,
            name="left",
            offset=(-23, -70),
            **kwargs,
        )

    @classmethod
    def create_right(cls, parent: Lumen, **kwargs):
        def z():
            _, z_max = parent.z_limits
            z = parent.z()
            return z_max - z

        def move_z(z: float):
            _, z_max = parent.z_limits
            z = parent.z()
            parent.move_z(z_max - z)

        return cls(
            _parent=parent,
            _r=parent.b,
            _move_r=parent.move_b,
            _z=z,
            _move_z=move_z,
            name="right",
            offset=(23, -70),
            **kwargs,
        )

    def reset(self):
        reset_fields(self, exclude=("offset", "name", "_log"))

    # Properties and introspection

    def tip_xy(self) -> Vec2:
        return self.xy() + self.runout_at_tip()

    def runout_at_tip(self):
        # nozzle runout causes the tip of the nozzle to appear displaced from the nozzle's position. this is
        # represented by a circle and a phase- for example, runout=(0, 0, 1) and phase=0 would cause the tip to appear
        # (+1, +0) from the nozzle position when the nozzle is at 0 deg rotation. Changing the phase to 90
        x, y, r = self.runout_circle
        center = Vec2(x, y)
        total_rotation = self.r().degrees + self.runout_phase
        runout = center + Vec2(r, 0).rotate(Angle(degrees=total_rotation))
        return runout

    def tip_pose(self) -> Matrix3:
        return Matrix3.create_translation(self.tip_xy()) @ Matrix3.create_rotation(self.r())

    def part_pose(self) -> Matrix3:
        return self.tip_pose() @ self._relative_part_pose

    def part(self) -> Part | None:
        return self._part

    # Movement

    def xyzr(self) -> tuple[Vec3, Angle]:
        xy = self._parent.xy() + Vec2(self.offset)
        z = self._z()
        r = self._r()
        return Vec3(xy, z), r

    def move_xyzr(self, xyz: Vec3Like, r: AngleOrDegrees):
        xyz = Vec3(xyz)
        xy = xyz.xy - Vec2(self.offset)
        self._move_z(xyz.z)
        self._parent.move_xy(xy)
        self._move_r(Angle(degrees=r))

    def xyz(self):
        xyz, _ = self.xyzr()
        return xyz

    def move_xyz(self, xyz: Vec3Like):
        self.move_xyzr(xyz, self.r())

    def xy(self) -> Vec2:
        return self.xyz().xy

    def move_xy(self, xy: Vec2Like):
        self.move_xyz(Vec3(xy, self.z()))

    def z(self) -> float:
        return self._z()

    def move_z(self, z: float):
        self._move_z(z)

    def safe_z(self) -> float:
        return self._parent.safe_z

    def move_safe_z(self):
        self._parent.move_safe_z()

    def r(self) -> Angle:
        return self._r()

    def move_r(self, r: AngleOrDegrees):
        self._move_r(Angle(degrees=r))

    def move_to_datum(self):
        self.move_xyz(Vec3(self._parent.datum_xy(), self.safe_z()))

    def move_to_camera(self):
        self.move_xyz(self._parent.bottom_camera_xyz())

    # Vacuum

    def vacuum_enabled(self) -> bool:
        return self._valve_enabled and self._pump_enabled

    def vacuum_completely_disabled(self) -> bool:
        return self._valve_enabled is False and self._pump_enabled is False

    def enable_vacuum(self):
        self._valve_enabled = True
        self._pump_enabled = True
        self._apply_vacuum_grab_and_drop()

    def disable_vacuum(self):
        self._valve_enabled = False
        self._pump_enabled = False
        self._apply_vacuum_grab_and_drop()

    def pump_enabled(self) -> bool:
        return self._pump_enabled

    def enable_pump(self):
        self._pump_enabled = True
        self._apply_vacuum_grab_and_drop()

    def disable_pump(self):
        self._pump_enabled = False
        self._apply_vacuum_grab_and_drop()

    def valve_enabled(self) -> bool:
        return self._valve_enabled

    def enable_valve(self):
        self._valve_enabled = True
        self._apply_vacuum_grab_and_drop()

    def disable_valve(self):
        self._valve_enabled = False
        self._apply_vacuum_grab_and_drop()

    def pressure(self) -> int:
        return self._pressure

    def set_pressure(self, pressure: int):
        self._pressure = pressure

    # Part grab/drop

    def _apply_vacuum_grab_and_drop(self):
        if not self._parent.vacuum_grab_enabled:
            return

        if self.vacuum_enabled():
            self.grab_part()
        elif self.vacuum_completely_disabled():
            self.drop_part()

    def grab_part(
        self,
        *,
        check_vacuum: bool = True,
        check_already_has_part: bool = True,
        use_vacuum_tolerance: bool | float = True,
    ) -> Part | Literal["already_has_part", "vacuum_is_off", "no_part_found"]:
        """Attempts to 'grab' a part using this nozzle. This succeeds if:

        1. The nozzle's associated vacuum pump is on.
        2. The nozzle's associated valve is on.
        3. The nozzle close enough to the part.

        If all checks pass, the part will be attached to the nozzle and removed from the workspace.
        """
        if check_already_has_part and (part := self.part()) is not None:
            self._log.debug(
                "not grabbing; already have part",
                current_part=part.name,
                current_part_definition=part.definition.name,
            )
            return "already_has_part"

        if check_vacuum and not self.vacuum_enabled():
            self._log.debug("not grabbing; vacuum is off")
            return "vacuum_is_off"

        match use_vacuum_tolerance:
            case True:
                vacuum_tolerance = self._parent.vacuum_grab_tolerance
            case False:
                vacuum_tolerance = 1e-6
            case float() | int():
                vacuum_tolerance = use_vacuum_tolerance

        part = self._parent.find_part_by_xyz(self.xyz(), tolerance=vacuum_tolerance)

        if part is None:
            self._log.debug("not grabbing; no part found", vacuum_tolerance=vacuum_tolerance)
            return "no_part_found"

        self.attach_part(part)
        self._parent.remove_part(part)

        self._log.success("part grabbed", part=part.name, part_definition=part.definition.name)

        return part

    def drop_part(
        self, *, check_vacuum: bool = True, gravity: bool = True
    ) -> Part | Literal["no_part", "vacuum_is_on"]:
        """Attempts to 'drop' this nozzle's part. This succeeds if:

        1. The nozzle has a part attached.
        2. The nozzle's associated valve is off. (the state of the pump does not matter)

        If all checks pass, the part will be detached from the nozzle, added to the workspace, and moved so it contacts
        the top of any board below it.
        """
        if check_vacuum and self.vacuum_enabled():
            self._log.debug("not dropping; vacuum is on")
            return "vacuum_is_on"

        if (part := self.detach_part()) is None:
            self._log.debug("not dropping; no part")
            return "no_part"

        self._parent.add_part(part)

        if not gravity:
            self._log.success(
                "dropped part",
                part=part.name,
                part_defintion=part.definition.name,
                xyz=part.xyz(),
                r=part.r(),
            )
            return part

        pose = part.pose()
        obb = part.posed_obb()
        thickness = part.thickness()

        board = self._parent.find_board_by_obb2(obb)

        if board:
            z = self._parent.workplane_z
        else:
            z = 0

        part.set_pose(pose, z=z + thickness)

        self._log.success(
            "dropped part with gravity",
            part=part.name,
            part_defintion=part.definition.name,
            xyz=part.xyz(),
            r=part.r(),
            board=board.name if board is not None else None,
        )

        return part

    @overload
    def attach_part(self, part: Part, /) -> Part: ...

    @overload
    def attach_part(
        self,
        /,
        *,
        definition: PartDefinition | str,
        name: str | None = None,
        offset: Vec2Like = (0, 0),
        rotation: AngleOrDegrees = 0,
    ) -> Part: ...

    def attach_part(
        self,
        part: Part | None = None,
        /,
        *,
        definition: PartDefinition | str | None = None,
        name: str | None = None,
        offset: Vec2Like = (0, 0),
        rotation: AngleOrDegrees = 0,
    ) -> Part:
        """Attaches a part to this nozzle, effectively making it move and rotate with this nozzle.

        This can be used directly to set the nozzle's current part, but can also be invoked through `grab_part()` and
        automatically through the vacuum grab/drop logic.
        """
        if part is None:
            assert definition is not None
            part = Part.create(
                definition=definition,
                name=name,
                position=self.tip_xy() + offset,
                rotation=self.r() + Angle(degrees=rotation),
                z_top=self.z(),
            )

        pose = self.tip_pose()
        pose_inv = pose.inverse()
        part_pose = part.pose()

        relative = pose_inv @ part_pose
        self._relative_part_pose = relative

        part.set_pose(self.part_pose, z=self.z)

        self._part = part
        return self._part

    def detach_part(self) -> Part | None:
        """Detaches the current part from the nozzle, allow it to be positioned independently of the nozzle.

        This can be used directly to remove the nozzle's current part, but can also be invoked through `drop_part()`
        and automatically through the vacuum grab/drop logic."""
        if (part := self._part) is None:
            return None

        self._part = None

        # this changes the part's pose from a dynamic one (which calls self.part_pose) to a static one.
        current_pose = part.pose()
        current_z = part.z()
        part.set_pose(current_pose, z=current_z)

        return part

    def clear_part(self):
        self._part = None
