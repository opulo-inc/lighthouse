# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from glimmer import cameraio
from glimmer.common import logging, resources
from glimmer.common.geometry import Vec2
from glimmer.common.result import Err, Ok, Result, is_err
from glimmer.dogfood.app import settings as settingspkg
from glimmer.pnp import types as pnptypes

from .openpnp import schema

log = logging.named("importer")


@dataclass
class ImportError(ValueError):
    message: str


@dataclass
class Files:
    machine: schema.Machine | None = None
    boards: dict[str, schema.Board] = field(default_factory=dict)
    jobs: dict[str, schema.Job] = field(default_factory=dict)

    def load(self, path: Path):
        if path.is_dir():
            for file in path.glob("*.xml"):
                if is_err(err := self.load(file)):
                    return err
            return Ok(None)

        if not path.is_file():
            return Err(ImportError(f"Path {path} is not a file or directory"))

        match path.suffixes:
            case [".xml"] if path.stem == "machine":
                match schema.load_machine(path):
                    case Ok(machine):
                        log.success(f"loaded machine from {path!s}")
                        self.machine = machine
                    case Err() as err:
                        return err
            case [".board", ".xml"]:
                match schema.load_board(path):
                    case Ok(board):
                        log.success(f"loaded board from {path!s}")
                        self.boards[path.name] = board
                    case Err() as err:
                        return err
            case [".job", ".xml"]:
                match schema.load_job(path):
                    case Ok(board):
                        log.success(f"loaded job from {path!s}")
                        self.jobs[path.name] = board
                    case Err() as err:
                        return err
            case _:
                # Unrecognized file, ignore it.
                log.warn(f"skipping unknown file {path!s}")
                return Ok(None)

        return Ok(None)


def default_settings() -> settingspkg.Settings:
    return settingspkg.load_settings(resources.path("default-settings.toml"))


def settings_from_machine(
    src: schema.Machine | None,
    dst: settingspkg.Settings | None = None,
) -> Result[settingspkg.Settings, ImportError]:
    if src is None:
        return Err(ImportError("no machine configuration loaded!"))

    if dst is None:
        dst = default_settings()

    match _extract_settings(src):
        case Err() as err:
            return err
        case Ok((src, src_top, src_bottom, src_head, src_left, src_right)):
            pass

    # Cameras
    # NOTE: We ignore most of the camera settings here, we really just want the
    # px/mm, controls, and position.

    _apply_px_per_mm(src_top, dst.pnp.top_camera)
    _apply_controls(src_top, dst.cameraio.top.controls)

    _apply_px_per_mm(src_bottom, dst.pnp.bottom_camera)
    _apply_controls(src_bottom, dst.cameraio.bottom.controls)

    if (o := src_bottom.head_offsets) and o.x != 0 and o.y != 0:
        dst.pnp.bottom_camera.position = Vec2(o.x, o.y)
        dst.pnp.bottom_camera.focal_plane_z = o.z

    # Nozzles
    dst_left = dst.pnp.nozzles["left"]
    dst_right = dst.pnp.nozzles["right"]

    if (o := src_left.head_offsets) and o.x != 0 and o.y != 0:
        dst_left.offset = Vec2(o.x, o.y)

    if (o := src_right.head_offsets) and o.x != 0 and o.y != 0:
        dst_right.offset = Vec2(o.x, o.y)

    # Pick-and-place
    dst.pnp.park_position = Vec2(
        src_head.park_location.x,
        src_head.park_location.y,
    )

    dst.pnp.homing_fiducial_position = Vec2(
        src_head.homing_fiducial_location.x,
        src_head.homing_fiducial_location.y,
    )

    if (o := src_head.calibration_primary_fiducial_location) and o.z != 0:
        dst.pnp.workplane_z = o.z

    if dst.pnp.workplane_z < 4.5:
        log.warn(
            f"workplane Z is too low at {dst.pnp.workplane_z:0.2f} mm, setting to 4.5 mm to avoid collisions!!",
        )
        dst.pnp.workplane_z = 4.5

    if (o := src.discard_location) and o.x != 0 and o.y != 0:
        dst.pnp.discard_position = Vec2(o.x, o.y)

    return Ok(dst)


def _extract_settings(src: schema.Machine | None):
    if not src:
        return Err(ImportError("no machine configuration loaded!"))

    if len(src.cameras) != 1:
        return Err(ImportError(f"expected exactly one bottom camera, found {len(src.cameras)}"))

    src_bottom = src.cameras[0]

    if len(src.heads) != 1:
        return Err(ImportError(f"expected exactly one head, found {len(src.heads)}"))

    src_head = src.heads[0]

    if len(src_head.cameras) != 1:
        return Err(ImportError(f"expected exactly one top camera, found {len(src_head.cameras)}"))

    src_top = src_head.cameras[0]

    if len(src_head.nozzles) != 2:
        return Err(ImportError(f"expected exactly two nozzles, found {len(src_head.nozzles)}"))

    src_left, src_right = src_head.nozzles

    return Ok((src, src_top, src_bottom, src_head, src_left, src_right))


def _apply_px_per_mm(src: schema.Camera, dst: pnptypes.CameraSettings):
    if (u := src.units_per_pixel) is not None and u.x != 0 and u.y != 0:
        dst.pixels_per_mm = 1 / ((u.x + u.y) / 2)


def _apply_controls(src: schema.Camera, dst: cameraio.CameraControlValues):
    if (v := src.back_light_compensation) is not None:
        dst.backlight_compensation = v
    if (v := src.brightness) is not None:
        dst.brightness = v
    if (v := src.contrast) is not None:
        dst.contrast = v
    if (v := src.exposure) is not None:
        dst.exposure_time = v
    if (v := src.gain) is not None:
        dst.gain = v
    if (v := src.gamma) is not None:
        dst.gamma = v
    if (v := src.hue) is not None:
        dst.hue = v
    if (v := src.power_line_frequency) is not None:
        dst.power_line_frequency = v
    if (v := src.saturation) is not None:
        dst.saturation = v
    if (v := src.sharpness) is not None:
        dst.sharpness = v
    if (v := src.white_balance) is not None:
        dst.white_balance_temperature = v
