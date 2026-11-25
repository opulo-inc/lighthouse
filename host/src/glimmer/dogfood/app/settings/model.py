# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

from loglady import CapturedException

from glimmer.cameraio.cameraio import CameraIOSettings
from glimmer.cameraio.v4l2.types import AutoExposureMode
from glimmer.common import dataclasses_ext
from glimmer.common.geometry import BBox3, Vec2, Vec3
from glimmer.common.result import Err, Ok, Result
from glimmer.machineio.lumen_machineio import LumenMachineIOSettings
from glimmer.machineio.motion_controller import LightRGBA
from glimmer.pnp.types import PickAndPlaceSettings


# TODO: HACK: This is mostly a temporary solution to handle all of the settings of the low-level IO classes since
# they're quite disparate. SimplifiedSettings is what the user sees. Eventually, it probably makes sense drop settings
# from these low-level IO classes.
@dataclass(kw_only=True, slots=True)
class FullSettings:
    cameraio: CameraIOSettings = field(default_factory=CameraIOSettings)
    pnp: PickAndPlaceSettings = field(default_factory=PickAndPlaceSettings)
    machineio: LumenMachineIOSettings = field(default_factory=LumenMachineIOSettings)

    homing_fiducial_hunt_position: Vec2 = field(default_factory=Vec2)
    homing_fiducial_light_sensitivity: float = field(default=0.5)
    homing_fiducial_diameter: float = field(default=1.0)
    homing_fiducial_margin: float = field(default=0.25)


@dataclass(kw_only=True, slots=True)
class SimplifiedSettings:
    # Machine & pnp configuration
    serial_port: str | None = None
    axes_limits_low: Vec3
    axes_limits_high: Vec3
    velocity_mm_s: float
    acceleration_mm_s2: float
    safe_z: float
    park_position: Vec2
    discard_position: Vec2
    workplane_z: float
    pick_dwell_time: float
    place_dwell_time: float
    left_nozzle_offset: Vec2
    right_nozzle_offset: Vec2

    # NOTE: Note: all other calibration positions (nozzle offset, camera position, etc.) are derived from the nominal
    # visual home position. If this is changed, it invalidates all other calibration values! This typically shouldn't
    # be changed unless it is wildly different from the hunt position.
    nominal_homing_fiducial_position: Vec2
    # This is the uncalibrated starting position for finding the homing fiducial.
    homing_fiducial_hunt_position: Vec2
    homing_fiducial_light_sensitivity: float
    homing_fiducial_diameter: float
    homing_fiducial_margin: float

    # Camera configuration
    top_camera_device: str | None = None
    top_camera_rotation: float
    top_camera_flip_horizontal: bool
    top_camera_flip_vertical: bool
    top_camera_exposure: int | None = None
    top_camera_gain: int | None = None
    top_camera_gamma: int | None = None
    top_camera_brightness: int | None = None
    top_camera_contrast: int | None = None
    top_camera_saturation: int | None = None
    top_camera_pixels_per_mm: float
    top_camera_settle_time: float
    top_camera_focal_z: float
    top_camera_light: LightRGBA

    bottom_camera_device: str | None = None
    bottom_camera_rotation: float
    bottom_camera_flip_horizontal: bool
    bottom_camera_flip_vertical: bool
    bottom_camera_exposure: int | None = None
    bottom_camera_gain: int | None = None
    bottom_camera_gamma: int | None = None
    bottom_camera_brightness: int | None = None
    bottom_camera_contrast: int | None = None
    bottom_camera_saturation: int | None = None
    bottom_camera_pixels_per_mm: float
    bottom_camera_settle_time: float
    bottom_camera_focal_z: float
    bottom_camera_position: Vec2
    bottom_camera_light: LightRGBA

    @classmethod
    def create_default(cls) -> SimplifiedSettings:
        return cls.create_from_settings(FullSettings())

    @classmethod
    def create_from_settings(cls, settings: FullSettings) -> SimplifiedSettings:
        return cls(
            serial_port=settings.machineio.port,
            axes_limits_low=settings.machineio.motion.axes_limits[0],
            axes_limits_high=settings.machineio.motion.axes_limits[1],
            velocity_mm_s=settings.machineio.motion.velocity_mm_s,
            acceleration_mm_s2=settings.machineio.motion.acceleration_mm_s2,
            safe_z=settings.machineio.motion.safe_z,
            park_position=settings.pnp.park_position,
            discard_position=settings.pnp.discard_position,
            workplane_z=settings.pnp.workplane_z,
            pick_dwell_time=settings.pnp.pick_dwell_time,
            place_dwell_time=settings.pnp.place_dwell_time,
            nominal_homing_fiducial_position=settings.pnp.homing_fiducial_position,
            homing_fiducial_hunt_position=settings.homing_fiducial_hunt_position,
            homing_fiducial_light_sensitivity=settings.homing_fiducial_light_sensitivity,
            homing_fiducial_diameter=settings.homing_fiducial_diameter,
            homing_fiducial_margin=settings.homing_fiducial_margin,
            left_nozzle_offset=settings.pnp.nozzles["left"].offset,
            right_nozzle_offset=settings.pnp.nozzles["right"].offset,
            top_camera_device=settings.cameraio.top.config.device,
            top_camera_rotation=settings.cameraio.top.transforms.rotate,
            top_camera_flip_horizontal=settings.cameraio.top.transforms.flip_horizontal,
            top_camera_flip_vertical=settings.cameraio.top.transforms.flip_vertical,
            top_camera_exposure=settings.cameraio.top.controls.exposure_time,
            top_camera_gain=settings.cameraio.top.controls.gain,
            top_camera_gamma=settings.cameraio.top.controls.gamma,
            top_camera_brightness=settings.cameraio.top.controls.brightness,
            top_camera_contrast=settings.cameraio.top.controls.contrast,
            top_camera_saturation=settings.cameraio.top.controls.saturation,
            top_camera_pixels_per_mm=settings.pnp.top_camera.pixels_per_mm,
            top_camera_settle_time=settings.pnp.top_camera.settle_time,
            top_camera_focal_z=settings.pnp.top_camera.focal_plane_z,
            top_camera_light=settings.machineio.motion.default_top_light,
            bottom_camera_device=settings.cameraio.bottom.config.device,
            bottom_camera_rotation=settings.cameraio.bottom.transforms.rotate,
            bottom_camera_flip_horizontal=settings.cameraio.bottom.transforms.flip_horizontal,
            bottom_camera_flip_vertical=settings.cameraio.bottom.transforms.flip_vertical,
            bottom_camera_exposure=settings.cameraio.bottom.controls.exposure_time,
            bottom_camera_gain=settings.cameraio.bottom.controls.gain,
            bottom_camera_gamma=settings.cameraio.bottom.controls.gamma,
            bottom_camera_brightness=settings.cameraio.bottom.controls.brightness,
            bottom_camera_contrast=settings.cameraio.bottom.controls.contrast,
            bottom_camera_saturation=settings.cameraio.bottom.controls.saturation,
            bottom_camera_pixels_per_mm=settings.pnp.bottom_camera.pixels_per_mm,
            bottom_camera_settle_time=settings.pnp.bottom_camera.settle_time,
            bottom_camera_focal_z=settings.pnp.bottom_camera.focal_plane_z,
            bottom_camera_light=settings.machineio.motion.default_bottom_light,
            bottom_camera_position=settings.pnp.bottom_camera.position,
        )

    def apply(self, settings: FullSettings):

        # Compare changes to determine next actions.
        changes = dataclasses_ext.changes(SimplifiedSettings.create_from_settings(settings), self)

        result = ApplyActions(
            restart_machineio=changes.any("serial_port"),
            update_machineio=changes.any(
                "velocity_mm_s",
                "acceleration_mm_s2",
                "bottom_camera_light",
                "top_camera_light",
            ),
            update_cameraio=changes.any(
                "top_camera_device",
                "bottom_camera_device",
                "top_camera_rotation",
                "top_camera_flip_horizontal",
                "top_camera_flip_vertical",
                "top_camera_exposure",
                "top_camera_gain",
                "top_camera_gamma",
                "top_camera_brightness",
                "top_camera_contrast",
                "top_camera_saturation",
                "bottom_camera_rotation",
                "bottom_camera_flip_horizontal",
                "bottom_camera_flip_vertical",
                "bottom_camera_exposure",
                "bottom_camera_gain",
                "bottom_camera_gamma",
                "bottom_camera_brightness",
                "bottom_camera_contrast",
                "bottom_camera_saturation",
            ),
            # For now, always require a PnP update.
            update_pnp=True,
        )

        settings.machineio.port = self.serial_port
        settings.machineio.motion.axes_limits = BBox3(self.axes_limits_low, self.axes_limits_high)
        settings.machineio.motion.velocity_mm_s = self.velocity_mm_s
        settings.machineio.motion.acceleration_mm_s2 = self.acceleration_mm_s2
        settings.machineio.motion.safe_z = self.safe_z
        settings.pnp.park_position = self.park_position
        settings.pnp.discard_position = self.discard_position
        settings.pnp.workplane_z = self.workplane_z
        settings.pnp.pick_dwell_time = self.pick_dwell_time
        settings.pnp.place_dwell_time = self.place_dwell_time
        settings.pnp.homing_fiducial_position = self.nominal_homing_fiducial_position
        settings.homing_fiducial_hunt_position = self.homing_fiducial_hunt_position
        settings.homing_fiducial_light_sensitivity = self.homing_fiducial_light_sensitivity
        settings.homing_fiducial_diameter = self.homing_fiducial_diameter
        settings.homing_fiducial_margin = self.homing_fiducial_margin
        settings.pnp.nozzles["left"].offset = self.left_nozzle_offset
        settings.pnp.nozzles["right"].offset = self.right_nozzle_offset

        if (device := self.top_camera_device) is not None:
            if device.startswith("http"):
                settings.cameraio.top.config.type = "external"
            else:
                settings.cameraio.top.config.type = "ustreamer"

        settings.cameraio.top.config.device = self.top_camera_device

        settings.cameraio.top.transforms.rotate = self.top_camera_rotation
        settings.cameraio.top.transforms.flip_horizontal = self.top_camera_flip_horizontal
        settings.cameraio.top.transforms.flip_vertical = self.top_camera_flip_vertical
        settings.cameraio.top.controls.auto_exposure_mode = AutoExposureMode.manual
        settings.cameraio.top.controls.exposure_time = self.top_camera_exposure
        settings.cameraio.top.controls.gain = self.top_camera_gain
        settings.cameraio.top.controls.gamma = self.top_camera_gamma
        settings.cameraio.top.controls.brightness = self.top_camera_brightness
        settings.cameraio.top.controls.contrast = self.top_camera_contrast
        settings.cameraio.top.controls.saturation = self.top_camera_saturation
        settings.pnp.top_camera.pixels_per_mm = self.top_camera_pixels_per_mm
        settings.pnp.top_camera.settle_time = self.top_camera_settle_time
        settings.pnp.top_camera.focal_plane_z = self.top_camera_focal_z
        settings.machineio.motion.default_top_light = self.top_camera_light

        if (device := self.bottom_camera_device) is not None:
            if device.startswith("http"):
                settings.cameraio.bottom.config.type = "external"
            else:
                settings.cameraio.bottom.config.type = "ustreamer"

        settings.cameraio.bottom.config.device = self.bottom_camera_device
        settings.cameraio.bottom.transforms.rotate = self.bottom_camera_rotation
        settings.cameraio.bottom.transforms.flip_horizontal = self.bottom_camera_flip_horizontal
        settings.cameraio.bottom.transforms.flip_vertical = self.bottom_camera_flip_vertical
        settings.cameraio.bottom.controls.auto_exposure_mode = AutoExposureMode.manual
        settings.cameraio.bottom.controls.exposure_time = self.bottom_camera_exposure
        settings.cameraio.bottom.controls.gain = self.bottom_camera_gain
        settings.cameraio.bottom.controls.gamma = self.bottom_camera_gamma
        settings.cameraio.bottom.controls.brightness = self.bottom_camera_brightness
        settings.cameraio.bottom.controls.contrast = self.bottom_camera_contrast
        settings.cameraio.bottom.controls.saturation = self.bottom_camera_saturation
        settings.pnp.bottom_camera.pixels_per_mm = self.bottom_camera_pixels_per_mm
        settings.pnp.bottom_camera.settle_time = self.bottom_camera_settle_time
        settings.pnp.bottom_camera.focal_plane_z = self.bottom_camera_focal_z
        settings.machineio.motion.default_bottom_light = self.bottom_camera_light
        settings.pnp.bottom_camera.position = self.bottom_camera_position

        return result


@dataclass(kw_only=True, slots=True, frozen=True)
class ApplyActions:
    restart_machineio: bool
    update_machineio: bool
    update_cameraio: bool
    update_pnp: bool

    @classmethod
    def all(cls):
        return cls(
            restart_machineio=True,
            update_machineio=True,
            update_cameraio=True,
            update_pnp=True,
        )

    def __or__(self, other: ApplyActions) -> ApplyActions:
        return ApplyActions(
            restart_machineio=self.restart_machineio or other.restart_machineio,
            update_machineio=self.update_machineio or other.update_machineio,
            update_cameraio=self.update_cameraio or other.update_cameraio,
            update_pnp=self.update_pnp or other.update_pnp,
        )


type ApplyResult = Result[ApplyActions, CapturedException]


@dataclass(kw_only=True, slots=True)
class SettingsState:
    full: FullSettings = field(default_factory=FullSettings)

    @property
    def simplified(self) -> SimplifiedSettings:
        return SimplifiedSettings.create_from_settings(self.full)

    pending_apply_actions: ApplyActions | None = None
    apply_result: ApplyResult | None = None

    def update_from_simplified(self, simplified: SimplifiedSettings) -> FullSettings:
        actions = simplified.apply(self.full)
        self.add_pending_actions(actions)
        return self.full

    def add_pending_actions(self, actions: ApplyActions) -> ApplyActions:
        if self.pending_apply_actions is None:
            self.pending_apply_actions = actions
        else:
            self.pending_apply_actions |= actions
        return self.pending_apply_actions

    def start_apply(self) -> ApplyActions:
        self.apply_result = None
        if self.pending_apply_actions is None:
            self.pending_apply_actions = ApplyActions.all()
        return self.pending_apply_actions

    def finish_apply(self, result: Result[None, ExceptionGroup]) -> ApplyResult:
        actions = self.pending_apply_actions or ApplyActions.all()

        match result:
            case Ok():
                self.apply_result = None
                self.pending_apply_actions = None
                self.apply_result = Ok(actions)
            case Err(e):
                self.apply_result = Err(CapturedException.create(e))

        return self.apply_result
