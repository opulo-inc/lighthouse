# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal, overload

from glimmer.cameraio import CameraControlValues
from glimmer.common.canvas2d import Color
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
    left_pump: bool = False
    right_pump: bool = False
    left_valve: bool = False
    right_valve: bool = False
    left_pressure: int = 0
    right_pressure: int = 0

    # Nozzles
    left_nozzle: NozzleModel = field(init=False)
    right_nozzle: NozzleModel = field(init=False)

    # Cameras
    top_camera: CameraModel = field(init=False)
    bottom_camera: CameraModel = field(init=False)

    # Visualizer
    visualizer: VisualizerState = field(init=False, default_factory=lambda: VisualizerState())

    # Nozzle mark (like the one made by the nozzle offset calibrator)
    nozzle_mark_circle: TupleXYR | None = None

    # Boards & parts
    boards: list[BoardModel] = field(init=False, default_factory=list)
    parts: list[PartModel] = field(init=False, default_factory=list)
    datum_board: BoardModel = field(init=False)

    # Vacuum grab/drop simulation
    vacuum_grab_enabled: bool = True  # if true, changing the pump/valve/vacuum state will attempt to grab parts.
    vacuum_grab_tolerance: float = 0.3  # mm
    vacuum_drop_enabled: bool = True  # if true, changing the pump/valve/vacuum state will attempt to drop parts.

    # Feeders
    photon: PhotonModel = field(init=False)

    # History
    movement_history: list[TupleXYZAB] = field(init=False, default_factory=list)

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

    # Nozzle shortcuts

    def left_xyzr(self) -> tuple[Vec3, Angle]:
        return self.left_nozzle.xyzr()

    def right_xyzr(self) -> tuple[Vec3, Angle]:
        return self.right_nozzle.xyzr()

    def left_xyz(self) -> Vec3:
        return self.left_nozzle.xyz()

    def right_xyz(self) -> Vec3:
        return self.right_nozzle.xyz()

    def left_r(self) -> Angle:
        return self.left_nozzle.r()

    def right_r(self) -> Angle:
        return self.right_nozzle.r()

    def left_xy(self) -> Vec2:
        return self.left_nozzle.xy()

    def right_xy(self) -> Vec2:
        return self.right_nozzle.xy()

    def move_left_xyzr(self, xyz: Vec3Like, r: AngleOrDegrees):
        return self.left_nozzle.move_xyzr(xyz, r)

    def move_right_xyzr(self, xyz: Vec3Like, r: AngleOrDegrees):
        return self.right_nozzle.move_xyzr(xyz, r)

    def move_left_xyz(self, xyz: Vec3Like):
        return self.left_nozzle.move_xyz(xyz)

    def move_right_xyz(self, xyz: Vec3Like):
        return self.right_nozzle.move_xyz(xyz)

    def move_left_xy(self, xy: Vec2Like):
        return self.left_nozzle.move_xy(xy)

    def move_right_xy(self, xy: Vec2Like):
        return self.right_nozzle.move_xy(xy)

    def move_left_z(self, z: float):
        return self.left_nozzle.move_z(z)

    def move_right_z(self, z: float):
        return self.right_nozzle.move_z(z)

    def move_left_r(self, r: AngleOrDegrees):
        return self.left_nozzle.move_r(r)

    def move_right_r(self, r: AngleOrDegrees):
        return self.right_nozzle.move_r(r)

    def move_left_to_camera(self):
        return self.left_nozzle.move_to_camera()

    def move_right_to_camera(self):
        return self.right_nozzle.move_to_camera()

    def move_left_to_datum(self):
        return self.left_nozzle.move_to_datum()

    def move_right_to_datum(self):
        return self.right_nozzle.move_to_datum()

    # Pumps, valves, and lights

    def enable_left_pump(self):
        self.left_pump = True
        self._apply_vacuum_grab_and_drop(self.left_nozzle)

    def disable_left_pump(self):
        self.left_pump = False
        self._apply_vacuum_grab_and_drop(self.left_nozzle)

    def enable_right_pump(self):
        self.right_pump = True
        self._apply_vacuum_grab_and_drop(self.right_nozzle)

    def disable_right_pump(self):
        self.right_pump = False
        self._apply_vacuum_grab_and_drop(self.right_nozzle)

    def enable_left_valve(self):
        self.left_valve = True
        self._apply_vacuum_grab_and_drop(self.left_nozzle)

    def disable_left_valve(self):
        self.left_valve = False
        self._apply_vacuum_grab_and_drop(self.left_nozzle)

    def enable_right_valve(self):
        self.right_valve = True
        self._apply_vacuum_grab_and_drop(self.right_nozzle)

    def disable_right_valve(self):
        self.right_valve = False
        self._apply_vacuum_grab_and_drop(self.right_nozzle)

    def enable_left_vacuum(self):
        self.enable_left_pump()
        self.enable_left_valve()
        self._apply_vacuum_grab_and_drop(self.left_nozzle)

    def enable_right_vacuum(self):
        self.enable_right_pump()
        self.enable_right_valve()
        self._apply_vacuum_grab_and_drop(self.right_nozzle)

    def disable_left_vacuum(self):
        self.disable_left_pump()
        self.disable_left_valve()
        self._apply_vacuum_grab_and_drop(self.left_nozzle)

    def disable_right_vacuum(self):
        self.disable_right_pump()
        self.disable_right_valve()
        self._apply_vacuum_grab_and_drop(self.right_nozzle)

    def left_vacuum_enabled(self):
        return self.left_pump and self.left_valve

    def right_vacuum_enabled(self):
        return self.right_pump and self.right_valve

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

    # Grabbing and dropping parts

    def _apply_vacuum_grab_and_drop(self, nozzle: NozzleModel):
        if not self.vacuum_grab_enabled:
            return

        if nozzle.vacuum_enabled():
            nozzle.grab_part()
        else:
            nozzle.drop_part()

    def grab_part(
        self,
        nozzle: NozzleModel,
        *,
        check_vacuum: bool = True,
        check_already_has_part: bool = True,
        use_vacuum_tolerance: bool | float = True,
    ) -> PartModel | Literal["already_has_part", "vacuum_is_off", "no_part_found"]:
        """Attempts to 'grab' a part using the given nozzle. This succeeds if:

        1. The nozzle's associated vacuum pump is on.
        2. The nozzle's associated valve is on.
        3. The nozzle close enough to the part.

        If all checks pass, the part will be attached to the nozzle and removed from the workspace.
        """
        if check_already_has_part and nozzle.part() is not None:
            return "already_has_part"

        if check_vacuum and not nozzle.vacuum_enabled():
            return "vacuum_is_off"

        match use_vacuum_tolerance:
            case True:
                vacuum_tolerance = self.vacuum_grab_tolerance
            case False:
                vacuum_tolerance = 0
            case float() | int():
                vacuum_tolerance = use_vacuum_tolerance

        xyz = nozzle.xyz()

        for n, part in enumerate(self.parts):
            posed = part.posed_bb3().grow(vacuum_tolerance, vacuum_tolerance, vacuum_tolerance)
            if posed.contains_point(xyz):
                nozzle.attach_part(part)
                self.parts.pop(n)

                return part

        return "no_part_found"

    def drop_part(
        self, nozzle: NozzleModel, *, check_vacuum: bool = True, gravity: bool = True
    ) -> PartModel | Literal["no_part", "vacuum_is_on"]:
        """Attempts to 'drop' a part from the given nozzle. This succeeds if:

        1. The nozzle has a part attached.
        2. The nozzle's associated valve is off. (the state of the pump does not matter)

        If all checks pass, the part will be detached from the nozzle, added to the workspace, and moved so it contacts
        the top of any board below it.
        """
        if check_vacuum and nozzle.vacuum_enabled():
            return "vacuum_is_on"

        if (part := nozzle.detach_part()) is None:
            return "no_part"

        self.parts.append(part)

        if not gravity:
            return part

        pose = part.pose()
        bbxy = part.posed_bb3().xy
        thickness = part.thickness()
        z = 0

        # see if the part is over a board. NOTE: this is *very* approximate
        for board in (*self.boards, self.datum_board):
            bb = board.posed_obb().bbox2
            if bb.grow(*bbxy.size).contains_bbox(bb):
                z = self.workplane_z

        part.set_pose(pose, z=z + thickness)

        return part


@dataclass(kw_only=True)
class NozzleModel:
    _parent: LumenModel
    _r: Callable[[], Angle]
    _move_r: Callable[[Angle], None]
    _z: Callable[[], float]
    _move_z: Callable[[float], None]
    _vacuum_enabled: Callable[[], bool]
    _enable_vacuum: Callable[[], None]
    _disable_vacuum: Callable[[], None]

    # offset from top camera to nozzle, same as pnp's `NozzleSettings.offset`
    offset: Vec2Like = (0, 0)
    runout_circle: TupleXYR = (0, 0, 0)
    runout_phase: float = 0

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
            _vacuum_enabled=parent.left_vacuum_enabled,
            _enable_vacuum=parent.enable_left_vacuum,
            _disable_vacuum=parent.disable_left_vacuum,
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
            _vacuum_enabled=parent.right_vacuum_enabled,
            _enable_vacuum=parent.enable_right_vacuum,
            _disable_vacuum=parent.disable_right_vacuum,
            offset=(23, -70),
            **kwargs,
        )

    def reset(self):
        reset_fields(self, exclude=("offset",))

    def enable_vacuum(self):
        self._enable_vacuum()

    def disable_vacuum(self):
        self._disable_vacuum()

    def vacuum_enabled(self) -> bool:
        return self._vacuum_enabled()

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

    def grab_part(
        self,
        *,
        check_vacuum: bool = True,
        check_already_has_part: bool = True,
        use_vacuum_tolerance: bool | float = True,
    ) -> PartModel | Literal["already_has_part", "vacuum_is_off", "no_part_found"]:
        return self._parent.grab_part(
            self,
            check_vacuum=check_vacuum,
            check_already_has_part=check_already_has_part,
            use_vacuum_tolerance=use_vacuum_tolerance,
        )

    def drop_part(
        self, *, check_vacuum: bool = True, gravity: bool = True
    ) -> PartModel | Literal["no_part", "vacuum_is_on"]:
        return self._parent.drop_part(self, check_vacuum=check_vacuum, gravity=gravity)

    @overload
    def attach_part(self, part: PartModel, /) -> PartModel: ...
    @overload
    def attach_part(
        self, info: PartInfo | str, /, *, offset: Vec2Like = (0, 0), rotation: AngleOrDegrees = 0
    ) -> PartModel: ...
    def attach_part(
        self, part_or_info: PartModel | PartInfo | str, /, *, offset: Vec2Like = (0, 0), rotation: AngleOrDegrees = 0
    ) -> PartModel:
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


@dataclass(kw_only=True)
class VisualizerState:
    # TODO: Move all this into Visualizer itself
    overview_render_size: ImageSize = (2000, 2000)
    debug_color: Color = "#f0f"
    workspace_color: Color = "#111"
    grid_color: Color = "#fff7"
    show_debug_markers: bool = False
