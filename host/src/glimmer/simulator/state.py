# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
State management for the simulator and visualizer.
"""

from __future__ import annotations

import functools
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, overload

from glimmer.cameraio import CameraControlValues
from glimmer.common import resources
from glimmer.common.canvas2d import Color, ImageBitmap
from glimmer.common.canvas2d.skia import SkiaSVGImage
from glimmer.common.geometry import (
    Angle,
    AngleOrDegrees,
    BBox2,
    BBox3,
    CameraPose,
    ImageSize,
    Matrix3,
    OBBox2,
    TupleXY,
    TupleXYR,
    Vec2,
    Vec2Like,
    Vec3,
    Vec3Like,
)
from glimmer.pnp.board_pose import BoardPose

type LightRGBA = tuple[int, int, int, int]


@dataclass
class SimulatorState:
    # GCode-level state
    x_axis: float = 0
    y_axis: float = 0
    z_axis: float = 0
    a_axis: float = 0
    b_axis: float = 0

    x_limits: TupleXY = (0, 433)  # Marlin: X_MIN_POS, X_MAX_POS
    y_limits: TupleXY = (0, 487)  # Marlin: Y_MIN_POS, Y_MAX_POS
    z_limits: TupleXY = (0, 63)  # Marlin: Z_MIN_POS, Z_MAX_POS

    position_mode: Literal["absolute"] | Literal["relative"] = "absolute"
    position_auto_report_interval: float = 0
    steppers_enabled: bool = True
    acceleration: float = 1000
    retract_acceleration: float = 3000
    travel_acceleration: float = 3000

    i2c_addr: int = 0
    i2c_buf: bytearray = field(default_factory=bytearray)
    i2c_count: int = 0
    i2c_mux: int = 0x0
    next_i2c_reply: bytes | None = None
    keepalive: float = 2

    # Peripheral state
    top_leds: LightRGBA = (0, 0, 0, 0)
    bottom_leds: LightRGBA = (0, 0, 0, 0)
    left_pump: bool = False
    right_pump: bool = False
    left_valve: bool = False
    right_valve: bool = False
    left_pressure: int = 0
    right_pressure: int = 0

    # Nozzle/part config & state
    left_nozzle: NozzleState = field(init=False)
    right_nozzle: NozzleState = field(init=False)

    # Camera config & state
    top_camera: CameraState = field(init=False)
    bottom_camera: CameraState = field(init=False)

    # Visualizer config & state
    visualizer: VisualizerState = field(default_factory=lambda: VisualizerState())

    # Other config & state
    workplane_z: float = 5  # The Z-height where the nozzle just touches the top of the datum board.
    focal_z: float = 31.5
    nozzle_mark_circle: TupleXYR | None = None

    # Boards & parts
    boards: list[BoardState] = field(default_factory=list)
    parts: list[PartState] = field(default_factory=list)
    datum_board: BoardState = field(init=False)

    def __post_init__(self):
        self.left_nozzle = NozzleState.create_left(self.left_xyz, lambda: self.left_r().degrees)  # TODO: Switch to xyzr
        self.right_nozzle = NozzleState.create_right(self.right_xyz, lambda: self.left_r().degrees)
        self.top_camera = CameraState.create_top(self.xy)
        self.bottom_camera = CameraState.create_bottom()
        self.datum_board = BoardState.create_datum()

    def limits(self) -> BBox3:
        x0, x1 = self.x_limits
        y0, y1 = self.y_limits
        z0, z1 = self.z_limits
        return BBox3((x0, y0, z0), (x1, y1, z1))

    def xyz(self) -> Vec3:
        return Vec3(self.x_axis, self.y_axis, self.z_axis)

    def move_xyz(self, xyz: Vec3Like):
        self.x_axis, self.y_axis, self.z_axis = xyz

    def xy(self) -> Vec2:
        return Vec2(self.x_axis, self.y_axis)

    def move_xy(self, xy: Vec2Like):
        self.x_axis, self.y_axis = xy

    def safe_z(self) -> float:
        return sum(self.z_limits) / 2

    def move_safe_z(self):
        self.move_xyz(Vec3(self.xy(), self.safe_z()))

    def left_xyz(self) -> Vec3:
        return self.xyz() + Vec3(self.left_nozzle.offset, 0)

    def right_xyz(self) -> Vec3:
        _, z_max = self.z_limits
        _, _, z = self.xyz()
        return self.xyz() + Vec2(self.right_nozzle.offset, z_max - z)

    def left_r(self) -> Angle:
        return Angle(degrees=self.a_axis)

    def right_r(self) -> Angle:
        return Angle(degrees=self.b_axis)

    def left_xy(self) -> Vec2:
        return self.left_xyz().xy

    def right_xy(self) -> Vec2:
        return self.right_xyz().xy

    def move_left_xyzr(self, xyz: Vec3Like, r: AngleOrDegrees):
        self.move_xyz(Vec3(xyz) - Vec3(self.left_nozzle.offset, 0))
        self.a_axis = Angle(degrees=r).degrees

    def move_right_xyzr(self, xyz: Vec3Like, r: AngleOrDegrees):
        _, z_max = self.z_limits
        xyz = Vec3(xyz)
        xy = xyz.xy - self.right_nozzle.offset
        z = z_max - xyz.z
        self.move_xyz(Vec3(xy, z))
        self.b_axis = Angle(degrees=r).degrees

    def move_left_xyz(self, xyz: Vec3Like):
        return self.move_left_xyzr(xyz, self.left_r())

    def move_right_xyz(self, xyz: Vec3Like):
        return self.move_left_xyzr(xyz, self.right_r())

    def move_left_xy(self, xy: Vec2Like):
        self.move_left_xyz(Vec3(xy, self.left_xyz().z))

    def move_right_xy(self, xy: Vec2Like):
        self.move_right_xyz(Vec3(xy, self.right_xyz().z))

    def move_left_z(self, z: float):
        xyz = self.left_xyz()
        self.move_left_xyz(Vec3(xyz.xy, z))

    def move_right_z(self, z: float):
        xyz = self.right_xyz()
        self.move_right_xyz(Vec3(xyz.xy, z))

    def move_left_r(self, r: AngleOrDegrees):
        self.move_left_xyzr(self.left_xyz(), r)

    def move_right_r(self, r: AngleOrDegrees):
        self.move_left_xyzr(self.left_xyz(), r)

    def move_left_to_camera(self):
        self.move_left_xyz(self.bottom_camera_xyz())

    def move_right_to_camera(self):
        self.move_right_xyz(self.bottom_camera_xyz())

    def bottom_camera_xyz(self) -> Vec3:
        return Vec3(self.bottom_camera.position(), self.focal_z)

    def datum_xy(self) -> Vec2:
        return Vec2(self.datum_board.position)

    def move_to_datum(self):
        self.move_xy(self.datum_xy())

    def move_left_to_datum(self):
        self.move_left_xyz(Vec3(self.datum_xy(), self.safe_z()))

    def move_right_to_datum(self):
        self.move_right_xyz(Vec3(self.datum_xy(), self.safe_z()))

    @overload
    def add_board(self, board: BoardState, /): ...
    @overload
    def add_board(self, info: BoardInfo | str, /, position: Vec2Like, rotation: AngleOrDegrees = 0): ...

    def add_board(
        self,
        board_or_info: BoardState | BoardInfo | str,
        /,
        position: Vec2Like = (0, 0),
        rotation: AngleOrDegrees = 0,
    ) -> BoardState:
        if not isinstance(board_or_info, BoardState):
            board = BoardState.create(board_or_info, position=position, rotation=rotation)
        else:
            board = board_or_info

        self.boards.append(board)
        return board

    @overload
    def add_part(self, part: PartState, /): ...
    @overload
    def add_part(
        self,
        info: PartInfo | str,
        /,
        position: Vec2Like,
        rotation: AngleOrDegrees = 0,
        z_top: float | None = None,
        z_bottom: float | None = None,
    ): ...

    def add_part(
        self,
        part_or_info: PartState | PartInfo | str,
        /,
        position: Vec2Like = (0, 0),
        rotation: AngleOrDegrees = 0,
        z_top: float | None = None,
        z_bottom: float | None = None,
    ) -> PartState:
        if not isinstance(part_or_info, PartState):
            part = PartState.create(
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

    def grab_part(self, nozzle: NozzleState):
        if nozzle.part is not None:
            return False

        xyz = nozzle.xyz()

        for n, part in enumerate(self.parts):
            posed = part.posed_bb3()
            if posed.contains_point(xyz):
                obb = part.posed_obb()
                offset = xyz.xy - obb.center
                rotation = obb.rotation

                nozzle.set_part(
                    part.info,
                    pick_offset=offset,
                    pick_rotation=rotation,
                )
                self.parts.pop(n)

                return True

        return False

    def drop_part(self, nozzle: NozzleState, *, gravity: bool = True):
        part_state = nozzle.get_part_state()
        if (info := part_state.info) is None:
            return False

        pose = part_state.pose()
        posed_bb = part_state.posed_bb3()
        pose = nozzle.part_pose()
        z = nozzle.xyz().z

        if gravity:
            bbxy = posed_bb.xy
            target_z = 0
            # see if the part is over a board. NOTE: this is approximate
            for board in (*self.boards, self.datum_board):
                bb = board.posed_obb().bbox2
                if bb.grow(*bbxy.size).contains_bbox(bb):
                    target_z = self.workplane_z
                    break

            z = target_z + info.thickness

        part_state = PartState(info=info, pose_=pose, z=z)

        self.parts.append(part_state)
        nozzle.set_part(None)

        return True


@dataclass(kw_only=True)
class NozzleState:
    _xyz: Callable[..., Vec3] = Vec3.zero
    _rotation: Callable[..., float] = lambda: 0

    # offset from top camera to nozzle, same as NozzleSettings.offset
    offset: Vec2Like = (0, 0)
    runout_circle: TupleXYR = (0, 0, 0)
    runout_phase: float = 0
    pick_offset: Vec2Like = (0, 0)
    pick_rotation: AngleOrDegrees = 0
    part: PartInfo | None = None

    @classmethod
    def create_left(cls, xyz: Callable[..., Vec3], rotation: Callable[..., float], **kwargs):
        return cls(_xyz=xyz, _rotation=rotation, offset=(-23, -70), **kwargs)

    @classmethod
    def create_right(cls, xyz: Callable[..., Vec3], rotation: Callable[..., float], **kwargs):
        return cls(_xyz=xyz, _rotation=rotation, offset=(23, -70), **kwargs)

    def xyz(self):
        xyz = self._xyz()
        return xyz

    def position(self) -> Vec2:
        return self.xyz().xy

    def rotation(self) -> Angle:
        return Angle(degrees=self._rotation())

    def tip_position(self) -> Vec2:
        return self.position() + self.runout()

    def runout(self):
        # nozzle runout causes the tip of the nozzle to appear displaced from the nozzle's position. this is
        # represented by a circle and a phase- for example, runout=(0, 0, 1) and phase=0 would cause the tip to appear
        # (+1, +0) from the nozzle position when the nozzle is at 0 deg rotation. Changing the phase to 90
        x, y, r = self.runout_circle
        center = Vec2(x, y)
        total_rotation = self.rotation().degrees + self.runout_phase
        runout = center + Vec2(r, 0).rotate(Angle(degrees=total_rotation))
        return runout

    def part_pose(self):
        return (
            Matrix3.create_identity()
            .translate(self.tip_position())
            .rotate(self.rotation())
            .translate(-Vec2(self.pick_offset))
            .rotate(Angle(degrees=self.pick_rotation))
        )

    def set_part(
        self,
        part: str | PartInfo | None,
        *,
        pick_offset: Vec2Like | None = None,
        pick_rotation: AngleOrDegrees | None = None,
    ):
        if isinstance(part, str):
            part = PartInfo.load(part)
        self.part = part

        if pick_offset is not None:
            self.pick_offset = pick_offset
        if pick_rotation is not None:
            self.pick_rotation = pick_rotation

    def get_part_state(self) -> PartState:
        part = self.part
        pose = self.part_pose()
        z = self.xyz().z
        return PartState(info=part, pose_=pose, z=z)


@dataclass(kw_only=True)
class BoardInfo:
    name: str = ""
    width: float = 0
    height: float = 0
    # NOTE: origin is from the bottom-left of the board.
    origin: Vec2Like = (0, 0)
    thickness: float = 1.6
    image: SkiaSVGImage

    @classmethod
    @functools.lru_cache
    def load(cls, name: str) -> BoardInfo:
        root = resources.path(f"boards/{name}")
        info = resources.read_toml(root / "board.toml")
        image_path = root / info["image"]
        image = SkiaSVGImage.load(image_path)

        width = info.get("width", image.intrinsic_width)
        height = info.get("height", image.intrinsic_height)

        assert width > 0
        assert height > 0

        board = cls(
            name=info["name"],
            width=width,
            height=height,
            image=image,
            thickness=info.get("thickness", 1.6),
            origin=tuple(info.get("origin", (0, 0))),
        )
        return board

    def size(self):
        return self.width, self.height

    def bbox2(self):
        return BBox2.create_center_and_size(self.origin, (self.width, self.height))

    def bbox3(self):
        bb2 = self.bbox2()
        return BBox3(Vec3(bb2.start.x, bb2.start.y, 0), Vec3(bb2.end.x, bb2.end.y, self.thickness))


@dataclass(kw_only=True)
class BoardState:
    info: BoardInfo
    position: Vec2Like
    rotation: AngleOrDegrees

    @classmethod
    def create(cls, info: BoardInfo | str, position: Vec2Like, rotation: AngleOrDegrees = 0):
        if isinstance(info, str):
            info = BoardInfo.load(info)

        return cls(
            info=info,
            position=position,
            rotation=rotation,
        )

    @classmethod
    def create_datum(cls, position: Vec2Like = (200, 200)):
        return cls.create(
            info="datum",
            position=position,
            rotation=0,
        )

    def pose(self) -> BoardPose:
        return BoardPose.create_from_position_and_rotation(position=self.position, rotation=self.rotation)

    def posed_obb(self) -> OBBox2:
        origin = Vec2(self.info.origin)
        size = Vec2(self.info.size())
        center = size.scale(0.5) - origin
        bb = OBBox2(center, size, 0)
        pose = self.pose()
        bb = bb.transform(pose.world.reverse)
        return bb


@dataclass(kw_only=True)
class PartInfo:
    name: str = ""
    width: float = 0
    height: float = 0
    thickness: float = 0
    anchor: Vec2Like = (0, 0)
    pixels_per_mm: float = 0

    _top_image_path: Path
    _bottom_image_path: Path

    @classmethod
    @functools.lru_cache
    def load(cls, name: str) -> PartInfo:
        root = resources.path(f"parts/{name}")
        info = resources.read_toml(root / "part.toml")
        part = cls(
            name=info["name"],
            width=info["width"],
            height=info["height"],
            thickness=info["thickness"],
            anchor=tuple(info["anchor"]),
            pixels_per_mm=info["pixels_per_mm"],
            _top_image_path=root / "top.png",
            _bottom_image_path=root / "bottom.png",
        )
        return part

    @classmethod
    @functools.cache
    def list(cls) -> list[str]:
        tomls = resources.path("parts").glob("**/part.toml")
        return sorted([info.parent.name for info in tomls])

    @functools.cached_property
    def top_image(self) -> ImageBitmap:
        return resources.read_image(self._top_image_path)

    @functools.cached_property
    def bottom_image(self) -> ImageBitmap:
        return resources.read_image(self._bottom_image_path)

    def bbox2(self):
        return BBox2.create_center_and_size(self.anchor, (self.width, self.height))

    def bbox3(self):
        bb2 = self.bbox2()
        return BBox3(Vec3(bb2.start, 0), Vec3(bb2.end, self.thickness))


@dataclass(kw_only=True)
class PartState:
    info: PartInfo | None
    position: Vec2Like = (0, 0)
    rotation: AngleOrDegrees = 0
    pose_: Matrix3 | None = None
    z: float = 0

    @classmethod
    def create(
        cls,
        info: PartInfo | str,
        position: Vec2Like,
        rotation: AngleOrDegrees = 0,
        z_top: float | None = None,
        z_bottom: float | None = None,
    ):
        if isinstance(info, str):
            info = PartInfo.load(info)

        if z_bottom is not None:
            z = z_bottom + info.thickness
        else:
            z = z_top or 0

        return cls(
            info=info,
            position=position,
            rotation=rotation,
            z=z,
        )

    def xy(self) -> Vec2:
        return Vec2(self.position)

    def xyz(self) -> Vec3:
        return Vec3(self.xy(), self.z)

    def pose(self) -> Matrix3:
        if self.pose_ is not None:
            return self.pose_
        return Matrix3.create_translation(self.xy()) @ Matrix3.create_rotation(self.rotation)

    def posed_obb(self) -> OBBox2:
        if self.info is None:
            return OBBox2.create_empty()

        pose = self.pose()
        bb = self.info.bbox2()
        obb = OBBox2.create_from_bbox2(bb)
        return obb.transform(pose)

    def posed_bb3(self) -> BBox3:
        if self.info is None:
            return BBox3.create_empty()

        # NOTE: This isn't a "perfect" bounding box because we don't have an OBBox3 class, so this just approximates
        # it using the bounding BBox2 of the posed OBBox2.
        posed_obb: OBBox2 = self.posed_obb()

        z = self.z
        thickness = self.info.thickness

        bb2 = posed_obb.bbox2
        bb3 = BBox3(Vec3(bb2.start, z), Vec3(bb2.end, z - thickness))
        return bb3


@dataclass(kw_only=True)
class CameraState:
    _position: Callable[..., Vec2] = Vec2.zero

    image_size: ImageSize = (1280, 720)
    pixels_per_mm: float = 100
    flip_y: bool = True
    settle_time: float = 0
    controls: CameraControlValues = field(default_factory=CameraControlValues)

    @classmethod
    def create_top(cls, xy: Callable[..., Vec2], **kwargs) -> CameraState:
        return cls(
            **kwargs,
            _position=xy,
            image_size=(1280, 720),
            pixels_per_mm=77,
            flip_y=True,
        )

    @classmethod
    def create_bottom(cls, **kwargs) -> CameraState:
        return cls(
            **kwargs,
            _position=lambda: Vec2(200, 150),
            image_size=(1280, 720),
            pixels_per_mm=31,
            flip_y=True,
        )

    def position(self) -> Vec2:
        return self._position()

    def pose(self) -> CameraPose:
        return CameraPose.create_from_known_properties(
            position=self.position(),
            image_size=self.image_size,
            pixels_per_mm=self.pixels_per_mm,
            flip_y=self.flip_y,
        )


@dataclass(kw_only=True)
class VisualizerState:
    # TODO: Move overview_render_size to Visualizer
    overview_render_size: ImageSize = (2000, 2000)
    debug_color: Color = "#f0f"
    workspace_color: Color = "#111"
    grid_color: Color = "#fff7"
    show_debug_markers: bool = False
