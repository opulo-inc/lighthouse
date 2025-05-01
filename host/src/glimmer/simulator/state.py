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
from typing import Literal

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
    datum_board_position: TupleXY = (200, 200)
    nozzle_mark_circle: TupleXYR | None = None

    # Boards & parts
    boards: list[BoardState] = field(default_factory=list)
    parts: list[PartState] = field(default_factory=list)

    def __post_init__(self):
        self.left_nozzle = NozzleState.create_left(self.left_xyz, lambda: self.a_axis)
        self.right_nozzle = NozzleState.create_right(self.right_xyz, lambda: self.b_axis)
        self.top_camera = CameraState.create_top(self.xy)
        self.bottom_camera = CameraState.create_bottom()

    def limits_bbox(self) -> BBox3:
        x0, x1 = self.x_limits
        y0, y1 = self.y_limits
        z0, z1 = self.z_limits
        return BBox3((x0, y0, z0), (x1, y1, z1))

    def xy(self) -> Vec2:
        return Vec2(self.x_axis, self.y_axis)

    def xyz(self) -> Vec3:
        return Vec3(self.x_axis, self.y_axis, self.z_axis)

    def left_xyz(self) -> Vec3:
        return self.xyz()

    def right_xyz(self) -> Vec3:
        x, y, z = self.xyz()
        _, z_max = self.z_limits
        return Vec3(x, y, z_max - z)

    def safe_z(self) -> float:
        return sum(self.z_limits) / 2

    def set_xy(self, xy: Vec2Like):
        self.x_axis, self.y_axis = xy

    def set_left_nozzle_position(self, xy: Vec2Like):
        xy = Vec2(xy) - self.left_nozzle.offset
        self.x_axis, self.y_axis = xy

    def set_right_nozzle_position(self, xy: Vec2Like):
        xy = Vec2(xy) - self.right_nozzle.offset
        self.x_axis, self.y_axis = xy

    def grab_part(self, nozzle: NozzleState):
        if nozzle.part is not None:
            return False

        xyz = nozzle.xyz()

        for part in self.parts:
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
                print(nozzle.pick_offset)
                self.parts.remove(part)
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
            for board in (*self.boards, self.datum_board()):
                bb = board.posed_obb().bbox2
                if bb.grow(*bbxy.size).contains_bbox(bb):
                    target_z = self.workplane_z
                    break

            z = target_z + info.thickness

        part_state = PartState(info=info, pose_=pose, z=z)

        self.parts.append(part_state)
        nozzle.set_part(None)

        return True

    def datum_board(self) -> BoardState:
        return BoardState(
            info=BoardInfo.load("datum"),
            position=self.datum_board_position,
            rotation=0,
        )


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
        offset = Vec2(self.offset)
        xy_ = xyz.xy + offset
        return Vec3(xy_, xyz.z)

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
