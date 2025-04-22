# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
State management for the simulator and visualizer.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal

from glimmer.cameraio.types import CameraControlValues
from glimmer.common.canvas2d.types import Color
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
)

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
    datum_board_position: TupleXY = (200, 200)
    nozzle_mark_circle: TupleXYR | None = None

    def __post_init__(self):
        self.left_nozzle = NozzleState.create_left(self.xy, lambda: self.a_axis)
        self.right_nozzle = NozzleState.create_right(self.xy, lambda: self.b_axis)
        self.top_camera = CameraState.create_top(self.xy)
        self.bottom_camera = CameraState.create_bottom()

    def limits_bbox(self) -> BBox3:
        x0, x1 = self.x_limits
        y0, y1 = self.y_limits
        z0, z1 = self.z_limits
        return BBox3((x0, y0, z0), (x1, y1, z1))

    def xy(self) -> Vec2:
        return Vec2(self.x_axis, self.y_axis)

    def safe_z(self) -> float:
        return sum(self.z_limits) / 2


@dataclass(kw_only=True)
class NozzleState:
    _xy: Callable[..., Vec2] = Vec2.zero
    _rotation: Callable[..., float] = lambda: 0

    # offset from top camera to nozzle, same as NozzleSettings.offset
    offset: Vec2Like = (0, 0)
    runout_circle: TupleXYR = (0, 0, 0)
    runout_phase: float = 0
    part: str | None = None
    pick_offset: Vec2Like = (0, 0)
    pick_rotation: AngleOrDegrees = 0

    @classmethod
    def create_left(cls, xy: Callable[..., Vec2], rotation: Callable[..., float], **kwargs):
        return cls(_xy=xy, _rotation=rotation, offset=(-23, -70), **kwargs)

    @classmethod
    def create_right(cls, xy: Callable[..., Vec2], rotation: Callable[..., float], **kwargs):
        return cls(_xy=xy, _rotation=rotation, offset=(23, -70), **kwargs)

    def position(self) -> Vec2:
        return self._xy() + Vec2(self.offset)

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

    def part_transform(self):
        return (
            Matrix3.create_identity()
            .translate(self.tip_position())
            .rotate(self.rotation())
            .rotate(Angle(degrees=self.pick_rotation))
            .translate(-Vec2(self.pick_offset))
        )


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
    overview_render_size: ImageSize = (2000, 2000)
    debug_color: Color = "#f0f"
    workspace_color: Color = "#111"
    grid_color: Color = "#fff7"
    show_debug_markers: bool = False
