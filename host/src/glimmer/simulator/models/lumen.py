# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from dataclasses import dataclass, field
from typing import overload

from glimmer.common.dataclasses_ext import reset_fields
from glimmer.common.geometry import (
    Angle,
    AngleOrDegrees,
    BBox2,
    BBox3,
    OBBox2,
    TupleXY,
    TupleXYR,
    Vec2,
    Vec2Like,
    Vec3,
    Vec3Like,
)

from .board import Board, BoardDefinition
from .camera import Camera
from .nozzle import Nozzle
from .part import Part, PartDefinition
from .photon import Photon
from .strip_feeder import StripFeeders
from .types import TupleRGBA8, TupleXYZAB


@dataclass(repr=False)
class Lumen:
    """A simulated model of the physical LumenPnP machine."""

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
    left_nozzle: Nozzle = field(init=False)
    right_nozzle: Nozzle = field(init=False)

    # Cameras
    top_camera: Camera = field(init=False)
    bottom_camera: Camera = field(init=False)

    # Nozzle mark (like the one made by the nozzle offset calibrator)
    nozzle_mark_circle: TupleXYR | None = None

    # Boards & parts
    boards: dict[str, Board] = field(default_factory=dict)
    parts: dict[str, Part] = field(default_factory=dict)

    datum_board: Board = field(init=False)

    # Vacuum grab/drop simulation
    vacuum_grab_enabled: bool = True  # if true, changing the pump/valve/vacuum state will attempt to grab parts.
    vacuum_grab_tolerance: float = 0.3  # mm
    vacuum_drop_enabled: bool = True  # if true, changing the pump/valve/vacuum state will attempt to drop parts.

    # Feeders
    photon: Photon = field(init=False)
    strip_feeders: StripFeeders = field(init=False)

    # History
    movement_history: list[TupleXYZAB] = field(default_factory=list)
    homed_axes: set[str] = field(default_factory=set)

    # Initialization
    def __post_init__(self):
        self.left_nozzle = Nozzle.create_left(self)
        self.right_nozzle = Nozzle.create_right(self)
        self.top_camera = Camera.create_top(self.xy)
        self.bottom_camera = Camera.create_bottom()
        self.datum_board = Board.create_datum()
        self.photon = Photon(
            _spawn_part=lambda definition, xyz, rotation: self.add_part(
                definition=definition,
                position=xyz.xy,
                z_top=xyz.z,
                rotation=rotation,
            ),
        )
        self.strip_feeders = StripFeeders(
            spawn_part_=lambda definition, xyz, rotation: self.add_part(
                definition=definition,
                position=xyz.xy,
                z_top=xyz.z,
                rotation=rotation,
            ),
        )

    def reset(self):
        reset_fields(self)
        for m in (
            self.left_nozzle,
            self.right_nozzle,
            self.photon,
            self.strip_feeders,
        ):
            m.reset()

        # NOTE: Is is possible that something is keeping references to the replaced instances here, in which case,
        # they'll fall out of sync. We could implement reset() on these, but it doesn't seem worth it yet.
        self.top_camera = Camera.create_top(self.xy)
        self.bottom_camera = Camera.create_bottom()
        self.datum_board = Board.create_datum()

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

    def clear_homed_axes(self):
        self.homed_axes.clear()

    def apply_axis_limits(self):
        if not self.axis_limits_enabled:
            return
        xyz = Vec3(self.x_axis, self.y_axis, self.z_axis)
        xyz = self.limits().constrain_point(xyz)
        self.x_axis, self.y_axis, self.z_axis = xyz

    def move_home(self):
        self.move_xyzab(self.xyzab_home)
        self.homed_axes.update("x", "y", "z", "a", "b")
        self._push_movement_history()

    def move_home_x(self):
        self.x_axis = self.xyzab_home[0]
        self.homed_axes.add("x")
        self._push_movement_history()

    def move_home_y(self):
        self.y_axis = self.xyzab_home[1]
        self.homed_axes.add("y")
        self._push_movement_history()

    def move_home_z(self):
        self.z_axis = self.xyzab_home[2]
        self.homed_axes.add("z")
        self._push_movement_history()

    def move_home_a(self):
        self.a_axis = self.xyzab_home[3]
        self.homed_axes.add("a")
        self._push_movement_history()

    def move_home_b(self):
        self.a_axis = self.xyzab_home[4]
        self.homed_axes.add("b")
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
    def add_board(self, board: Board, /) -> Board: ...

    @overload
    def add_board(
        self,
        /,
        *,
        definition: str | BoardDefinition,
        name: str | None = None,
        position: Vec2Like = (0, 0),
        rotation: AngleOrDegrees = 0,
    ) -> Board: ...

    def add_board(
        self,
        board: Board | None = None,
        /,
        *,
        definition: str | BoardDefinition | None = None,
        position: Vec2Like = (0, 0),
        rotation: AngleOrDegrees = 0,
        name: str | None = None,
    ) -> Board:
        if board is None:
            assert definition is not None
            board = Board.create(
                name=name,
                definition=definition,
                position=position,
                rotation=rotation,
            )

        self.boards[board.name] = board
        return board

    def remove_board(self, board: Board | str):
        name = board.name if isinstance(board, Board) else board
        self.boards.pop(name)

    @overload
    def add_part(self, part: Part, /) -> Part: ...

    @overload
    def add_part(
        self,
        /,
        *,
        definition: PartDefinition | str,
        name: str | None = None,
        position: Vec2Like = (0, 0),
        rotation: AngleOrDegrees = 0,
        z_top: float | None = None,
        z_bottom: float | None = None,
    ) -> Part: ...

    def add_part(
        self,
        part: Part | None = None,
        /,
        *,
        definition: PartDefinition | str | None = None,
        name: str | None = None,
        position: Vec2Like = (0, 0),
        rotation: AngleOrDegrees = 0,
        z_top: float | None = None,
        z_bottom: float | None = None,
    ) -> Part:
        if part is None:
            assert definition is not None
            part = Part.create(
                definition=definition,
                name=name,
                position=position,
                rotation=rotation,
                z_top=z_top,
                z_bottom=z_bottom or (self.workplane_z if z_top is None else None),
            )

        self.parts[part.name] = part
        return part

    def remove_part(self, part: Part | str):
        name = part.name if isinstance(part, Part) else part
        self.parts.pop(name)

    def find_part_by_xy(self, xy: Vec2, *, tolerance: float = 1e-6) -> Part | None:
        for part in self.parts.values():
            posed = part.posed_obb()
            if posed.contains_point(xy, tolerance=tolerance):
                return part
        return None

    def find_part_by_xyz(self, xyz: Vec3, *, tolerance: float = 1e-6) -> Part | None:
        for part in self.parts.values():
            posed = part.posed_bb3().grow(tolerance, tolerance, tolerance)
            if posed.contains_point(xyz):
                return part
        return None

    def _iter_boards(self, *, include_datum_board: bool) -> Generator[Board]:
        if include_datum_board:
            yield self.datum_board

        yield from self.boards.values()

    def find_board_by_xy(self, xy: Vec2, *, tolerance: float = 1e-6, include_datum_board: bool = True) -> Board | None:
        # NOTE: this is *very* approximate
        for board in self._iter_boards(include_datum_board=include_datum_board):
            posed = board.posed_obb()
            if posed.contains_point(xy, tolerance=tolerance):
                return board

        return None

    def find_board_by_obb2(self, bb: BBox2 | OBBox2, *, include_datum_board: bool = True) -> Board | None:
        if isinstance(bb, BBox2):
            bb = OBBox2.create_from_bbox2(bb)

        for board in self._iter_boards(include_datum_board=include_datum_board):
            posed = board.posed_obb()
            if posed.intersection_area(bb) > 0:
                return board

        return None
