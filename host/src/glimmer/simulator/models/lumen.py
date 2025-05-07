# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal, overload

from glimmer.cameraio import CameraControlValues
from glimmer.common.dataclasses_ext import reset_fields
from glimmer.common.geometry import (
    Angle,
    AngleOrDegrees,
    BBox3,
    CameraPose,
    ImageSize,
    Matrix3,
    TupleXY,
    TupleXYR,
    Vec2,
    Vec2Like,
    Vec3,
    Vec3Like,
)
from glimmer.common.geometry.bbox2 import BBox2
from glimmer.common.geometry.obbox2 import OBBox2

from .board import BoardInfo, BoardModel
from .part import PartInfo, PartModel
from .photon import PhotonModel
from .types import TupleRGBA8, TupleXYZAB


@dataclass
class LumenModel:
    # Axes
    x_axis: float = 0
    y_axis: float = 0
    z_axis: float = 0
    a_axis: float = 0
    b_axis: float = 0

    # Physical parameters
    x_limits: TupleXY = (0, 433)  # Marlin: X_MIN_POS, X_MAX_POS
    y_limits: TupleXY = (0, 487)  # Marlin: Y_MIN_POS, Y_MAX_POS
    z_limits: TupleXY = (0, 63)  # Marlin: Z_MIN_POS, Z_MAX_POS
    axis_limits_enabled: bool = True
    xyzab_home: TupleXYZAB = (0, 0, 0, 0, 0)
    workplane_z: float = 5  # The Z-height where the nozzle just touches the top of the datum board.
    safe_z: float = 31.5
    focal_z: float = 31.5

    # Peripherals
    top_leds: TupleRGBA8 = (0, 0, 0, 0)
    bottom_leds: TupleRGBA8 = (0, 0, 0, 0)

    # Nozzles
    left_nozzle: NozzleModel = field(init=False)
    right_nozzle: NozzleModel = field(init=False)

    # Cameras
    top_camera: CameraModel = field(init=False)
    bottom_camera: CameraModel = field(init=False)

    # Nozzle mark (like the one made by the nozzle offset calibrator)
    nozzle_mark_circle: TupleXYR | None = None

    # Boards & parts
    boards: list[BoardModel] = field(default_factory=list)
    parts: list[PartModel] = field(default_factory=list)
    datum_board: BoardModel = field(init=False)

    # Vacuum grab/drop simulation
    vacuum_grab_enabled: bool = True  # if true, changing the pump/valve/vacuum state will attempt to grab parts.
    vacuum_grab_tolerance: float = 0.3  # mm
    vacuum_drop_enabled: bool = True  # if true, changing the pump/valve/vacuum state will attempt to drop parts.

    # Feeders
    photon: PhotonModel = field(init=False)

    # History
    movement_history: list[TupleXYZAB] = field(default_factory=list)

    # Initialization
    def __post_init__(self):
        self.left_nozzle = NozzleModel.create_left(self)
        self.right_nozzle = NozzleModel.create_right(self)
        self.top_camera = CameraModel.create_top(self.xy)
        self.bottom_camera = CameraModel.create_bottom()
        self.datum_board = BoardModel.create_datum()
        self.photon = PhotonModel()

    def reset(self):
        reset_fields(self)
        for m in (
            self.left_nozzle,
            self.right_nozzle,
            self.photon,
        ):
            m.reset()
        # NOTE: Is is possible that something is keeping references to the replaced instances here, in which case,
        # they'll fall out of sync. We could implement reset() on these, but it doesn't seem worth it yet.
        self.top_camera = CameraModel.create_top(self.xy)
        self.bottom_camera = CameraModel.create_bottom()
        self.datum_board = BoardModel.create_datum()

    # Property shortcuts

    def limits(self) -> BBox3:
        x0, x1 = self.x_limits
        y0, y1 = self.y_limits
        z0, z1 = self.z_limits
        return BBox3((x0, y0, z0), (x1, y1, z1))

    def datum_xy(self) -> Vec2:
        return Vec2(self.datum_board.position)

    def bottom_camera_xyz(self) -> Vec3:
        return Vec3(self.bottom_camera.xy(), self.focal_z)

    # Axis movement

    def _push_movement_history(self):
        self.movement_history.append(self.xyzab())

    def clear_movement_history(self):
        self.movement_history.clear()

    def apply_axis_limits(self):
        if not self.axis_limits_enabled:
            return
        xyz = Vec3(self.x_axis, self.y_axis, self.z_axis)
        xyz = self.limits().constrain_point(xyz)
        self.x_axis, self.y_axis, self.z_axis = xyz

    def move_home(self):
        self.move_xyzab(self.xyzab_home)

    def move_home_x(self):
        self.x_axis = self.xyzab_home[0]
        self._push_movement_history()

    def move_home_y(self):
        self.y_axis = self.xyzab_home[1]
        self._push_movement_history()

    def move_home_z(self):
        self.z_axis = self.xyzab_home[2]
        self._push_movement_history()

    def move_home_a(self):
        self.a_axis = self.xyzab_home[3]
        self._push_movement_history()

    def move_home_b(self):
        self.a_axis = self.xyzab_home[4]
        self._push_movement_history()

    def xyzab(self) -> TupleXYZAB:
        return self.x_axis, self.y_axis, self.z_axis, self.a_axis, self.b_axis

    def move_xyzab(self, xyzab: TupleXYZAB):
        self.x_axis, self.y_axis, self.z_axis, self.a_axis, self.b_axis = xyzab
        self.apply_axis_limits()
        self._push_movement_history()

    def xyz(self) -> Vec3:
        return Vec3(self.x_axis, self.y_axis, self.z_axis)

    def move_xyz(self, xyz: Vec3Like):
        self.x_axis, self.y_axis, self.z_axis = xyz
        self.apply_axis_limits()
        self._push_movement_history()

    def xy(self) -> Vec2:
        return Vec2(self.x_axis, self.y_axis)

    def move_xy(self, xy: Vec2Like):
        self.x_axis, self.y_axis = xy
        self.apply_axis_limits()
        self._push_movement_history()

    def z(self) -> float:
        return self.z_axis

    def move_z(self, z: float):
        self.z_axis = z
        self.apply_axis_limits()
        self._push_movement_history()

    def move_safe_z(self):
        self.move_z(self.safe_z)

    def a(self) -> Angle:
        return Angle(degrees=self.a_axis)

    def move_a(self, a: AngleOrDegrees):
        self.a_axis = Angle(degrees=a).degrees
        self.apply_axis_limits()
        self._push_movement_history()

    def b(self) -> Angle:
        return Angle(degrees=self.b_axis)

    def move_b(self, b: AngleOrDegrees):
        self.b_axis = Angle(degrees=b).degrees
        self.apply_axis_limits()
        self._push_movement_history()

    def move_to_datum(self):
        self.move_xy(self.datum_xy())

    # Lights

    def set_top_light(self, rgba: TupleRGBA8):
        self.top_leds = rgba

    def set_bottom_light(self, rgba: TupleRGBA8):
        self.bottom_leds = rgba

    def enable_top_light(self):
        self.set_top_light((255, 255, 255, 255))

    def enable_bottom_light(self):
        self.set_bottom_light((255, 255, 255, 255))

    def disable_top_light(self):
        self.set_top_light((0, 0, 0, 0))

    def disable_bottom_light(self):
        self.set_bottom_light((0, 0, 0, 0))

    # Boards & parts

    @overload
    def add_board(self, board: BoardModel, /) -> BoardModel: ...
    @overload
    def add_board(self, info: BoardInfo | str, /, position: Vec2Like, rotation: AngleOrDegrees = 0) -> BoardModel: ...

    def add_board(
        self,
        board_or_info: BoardModel | BoardInfo | str,
        /,
        position: Vec2Like = (0, 0),
        rotation: AngleOrDegrees = 0,
    ) -> BoardModel:
        if not isinstance(board_or_info, BoardModel):
            board = BoardModel.create(board_or_info, position=position, rotation=rotation)
        else:
            board = board_or_info

        self.boards.append(board)
        return board

    @overload
    def add_part(self, part: PartModel, /) -> PartModel: ...
    @overload
    def add_part(
        self,
        info: PartInfo | str,
        /,
        position: Vec2Like,
        rotation: AngleOrDegrees = 0,
        z_top: float | None = None,
        z_bottom: float | None = None,
    ) -> PartModel: ...

    def add_part(
        self,
        part_or_info: PartModel | PartInfo | str,
        /,
        position: Vec2Like = (0, 0),
        rotation: AngleOrDegrees = 0,
        z_top: float | None = None,
        z_bottom: float | None = None,
    ) -> PartModel:
        if not isinstance(part_or_info, PartModel):
            part = PartModel.create(
                part_or_info,
                position=position,
                rotation=rotation,
                z_top=z_top,
                z_bottom=z_bottom or (self.workplane_z if z_top is None else None),
            )
        else:
            part = part_or_info

        self.parts.append(part)
        return part

    def remove_part(self, part: PartModel | int):
        if isinstance(part, int):
            self.parts.pop(part)
        else:
            self.parts.remove(part)

    def find_part_by_xy(self, xy: Vec2, *, tolerance: float = 1e-6) -> PartModel | None:
        for part in self.parts:
            posed = part.posed_obb()
            if posed.contains_point(xy, tolerance=tolerance):
                return part
        return None

    def find_part_by_xyz(self, xyz: Vec3, *, tolerance: float = 1e-6) -> PartModel | None:
        for part in self.parts:
            posed = part.posed_bb3().grow(tolerance, tolerance, tolerance)
            if posed.contains_point(xyz):
                return part
        return None

    def find_board_by_xy(
        self, xy: Vec2, *, tolerance: float = 1e-6, include_datum_board: bool = True
    ) -> BoardModel | None:
        # NOTE: this is *very* approximate
        boards = self.boards
        if include_datum_board:
            boards = [*self.boards, self.datum_board]

        for board in boards:
            posed = board.posed_obb()
            if posed.contains_point(xy, tolerance=tolerance):
                return board

        return None

    def find_board_by_obb2(self, bb: BBox2 | OBBox2, *, include_datum_board: bool = True) -> BoardModel | None:
        boards = self.boards
        if include_datum_board:
            boards = [*self.boards, self.datum_board]

        if isinstance(bb, BBox2):
            bb = OBBox2.create_from_bbox2(bb)

        for board in boards:
            posed = board.posed_obb()
            if posed.intersection_area(bb) > 0:
                return board

        return None


@dataclass(kw_only=True)
class NozzleModel:
    _parent: LumenModel
    _r: Callable[[], Angle]
    _move_r: Callable[[Angle], None]
    _z: Callable[[], float]
    _move_z: Callable[[float], None]

    # offset from top camera to nozzle, same as pnp's `NozzleSettings.offset`
    offset: Vec2Like = (0, 0)
    runout_circle: TupleXYR = (0, 0, 0)
    runout_phase: float = 0

    _pump_enabled: bool = False
    _valve_enabled: bool = False
    _pressure: int = 0

    _part: PartModel | None = None
    _relative_part_pose: Matrix3 = field(init=False, default_factory=Matrix3.create_identity)

    @classmethod
    def create_left(cls, parent: LumenModel, **kwargs):
        return cls(
            _parent=parent,
            _r=parent.a,
            _move_r=parent.move_a,
            _z=parent.z,
            _move_z=parent.move_z,
            offset=(-23, -70),
            **kwargs,
        )

    @classmethod
    def create_right(cls, parent: LumenModel, **kwargs):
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
            offset=(23, -70),
            **kwargs,
        )

    def reset(self):
        reset_fields(self, exclude=("offset",))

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

    def part(self) -> PartModel | None:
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
        else:
            self.drop_part()

    def grab_part(
        self,
        *,
        check_vacuum: bool = True,
        check_already_has_part: bool = True,
        use_vacuum_tolerance: bool | float = True,
    ) -> PartModel | Literal["already_has_part", "vacuum_is_off", "no_part_found"]:
        """Attempts to 'grab' a part using this nozzle. This succeeds if:

        1. The nozzle's associated vacuum pump is on.
        2. The nozzle's associated valve is on.
        3. The nozzle close enough to the part.

        If all checks pass, the part will be attached to the nozzle and removed from the workspace.
        """
        if check_already_has_part and self.part() is not None:
            return "already_has_part"

        if check_vacuum and not self.vacuum_enabled():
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
            return "no_part_found"

        self.attach_part(part)
        self._parent.remove_part(part)

        return part

    def drop_part(
        self, *, check_vacuum: bool = True, gravity: bool = True
    ) -> PartModel | Literal["no_part", "vacuum_is_on"]:
        """Attempts to 'drop' this nozzle's part. This succeeds if:

        1. The nozzle has a part attached.
        2. The nozzle's associated valve is off. (the state of the pump does not matter)

        If all checks pass, the part will be detached from the nozzle, added to the workspace, and moved so it contacts
        the top of any board below it.
        """
        if check_vacuum and self.vacuum_enabled():
            return "vacuum_is_on"

        if (part := self.detach_part()) is None:
            return "no_part"

        self._parent.parts.append(part)

        if not gravity:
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

        return part

    @overload
    def attach_part(self, part: PartModel, /) -> PartModel: ...
    @overload
    def attach_part(
        self, info: PartInfo | str, /, *, offset: Vec2Like = (0, 0), rotation: AngleOrDegrees = 0
    ) -> PartModel: ...
    def attach_part(
        self, part_or_info: PartModel | PartInfo | str, /, *, offset: Vec2Like = (0, 0), rotation: AngleOrDegrees = 0
    ) -> PartModel:
        """Attaches a part to this nozzle, effectively making it move and rotate with this nozzle.

        This can be used directly to set the nozzle's current part, but can also be invoked through `grab_part()` and
        automatically through the vacuum grab/drop logic.
        """
        if isinstance(part_or_info, PartModel):
            part = part_or_info
        else:
            part = PartModel.create(
                part_or_info,
                position=self.xy() + offset,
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

    def detach_part(self) -> PartModel | None:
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


@dataclass(kw_only=True)
class CameraModel:
    _xy: Callable[..., Vec2] = Vec2.zero

    image_size: ImageSize = (1280, 720)
    pixels_per_mm: float = 100
    flip_y: bool = True
    settle_time: float = 0
    controls: CameraControlValues = field(default_factory=CameraControlValues)

    # optional filters that help approximate the "real" camera.
    gamma: float | Literal[False] = False
    shot_noise: float | Literal[False] = False
    gaussian_noise: float | Literal[False] = False
    speckle_noise: float | Literal[False] = False

    @classmethod
    def create_top(cls, xy: Callable[..., Vec2], **kwargs) -> CameraModel:
        return cls(
            **kwargs,
            _xy=xy,
            image_size=(1280, 720),
            pixels_per_mm=77,
            flip_y=True,
        )

    @classmethod
    def create_bottom(cls, **kwargs) -> CameraModel:
        return cls(
            **kwargs,
            _xy=lambda: Vec2(200, 150),
            image_size=(1280, 720),
            pixels_per_mm=31,
            flip_y=True,
            # NOTE: This is an empirical value that works well enough for simulating the bottom camera, we could
            # get fancier and change this with the camera control's exposure.
            gamma=1.8,
            # shot_noise=0.05,
            # gaussian_noise=0.01,
            # speckle_noise=0.02,
        )

    def xy(self) -> Vec2:
        return self._xy()

    def pose(self) -> CameraPose:
        return CameraPose.create_from_known_properties(
            position=self.xy(),
            image_size=self.image_size,
            pixels_per_mm=self.pixels_per_mm,
            flip_y=self.flip_y,
        )
