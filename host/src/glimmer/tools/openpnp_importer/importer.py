# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from glimmer import cameraio
from glimmer.common import logging, resources
from glimmer.common.geometry import Angle, BBox2, BBox3, Vec2, Vec3
from glimmer.common.itertools_ext import first
from glimmer.common.result import Err, Ok, Result, is_err
from glimmer.dogfood.app import feeders as feederspkg
from glimmer.dogfood.app import job as jobpkg
from glimmer.dogfood.app import projects as projectspkg
from glimmer.dogfood.app import settings as settingspkg
from glimmer.pnp import types as pnptypes
from glimmer.pnp.board_pose import BoardPose

from . import openpnp as opnp

log = logging.named("importer")


@dataclass
class ImporterError(ValueError):
    message: str


@dataclass
class Importer:
    cfg: opnp.Config

    @classmethod
    def load(cls, path: str | Path) -> Result[Importer]:
        match opnp.load(Path(path)):
            case Err() as err:
                return err
            case Ok(cfg):
                return Ok(cls(cfg))

    def settings(self) -> Result[settingspkg.FullSettings, ImporterError]:
        return import_settings(self.cfg.machine)

    def project(self) -> Result[projectspkg.Project, ImporterError]:
        if not self.cfg.jobs:
            return Err(ImporterError("no job files found in configuration"))

        if len(self.cfg.jobs) > 1:
            log.warn("multiple job files found in configuration, only the first one will be imported")

        src = first(self.cfg.jobs.values())

        return import_project(self.cfg, src)


def default_settings() -> settingspkg.FullSettings:
    return settingspkg.toml.decoder.decode_from(resources.path("default-settings.toml"))


def import_settings(
    src: opnp.schema.Machine | None,
    dst: settingspkg.FullSettings | None = None,
) -> Result[settingspkg.FullSettings, ImporterError]:
    if src is None:
        return Err(ImporterError("no machine configuration loaded!"))

    if dst is None:
        dst = default_settings()

    match _extract_settings(src):
        case Err() as err:
            return err
        case Ok((src, src_x, src_y, src_z, src_top, src_bottom, src_head, src_left, src_right)):
            pass

    # Machine limits and such

    dst.machineio.motion.axes_limits = BBox3(
        Vec3(
            src_x.soft_limit_low or dst.machineio.motion.axes_limits.x1,
            src_y.soft_limit_high or dst.machineio.motion.axes_limits.y2,
            src_z.soft_limit_low or dst.machineio.motion.axes_limits.z1,
        ),
        Vec3(
            src_x.soft_limit_high or dst.machineio.motion.axes_limits.x2,
            src_y.soft_limit_low or dst.machineio.motion.axes_limits.y1,
            src_z.soft_limit_high or dst.machineio.motion.axes_limits.z2,
        ),
    )

    match tuple(filter(None, (src_x.feedrate_per_second, src_y.feedrate_per_second))):
        case (float(vx), float(vy)):
            dst.machineio.motion.velocity_mm_s = min(vx, vy)
        case (float(v),):
            dst.machineio.motion.velocity_mm_s = v
        case _:
            pass

    match tuple(filter(None, (src_x.acceleration_per_second_2, src_y.acceleration_per_second_2))):
        case (float(vx), float(vy)):
            dst.machineio.motion.acceleration_mm_s2 = min(vx, vy)
        case (float(v),):
            dst.machineio.motion.acceleration_mm_s2 = v
        case _:
            pass

    # Cameras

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


def _extract_settings(src: opnp.schema.Machine | None):
    if not src:
        return Err(ImporterError("no machine configuration loaded!"))

    axes_by_name = {axis.name: axis for axis in src.axes}

    src_x = axes_by_name.get("x")
    src_y = axes_by_name.get("y")
    src_z = axes_by_name.get("z", axes_by_name.get("z1"))

    if src_x is None or src_y is None or src_z is None:
        return Err(ImporterError("expected X, Y, and Z axes to be defined"))

    if len(src.cameras) != 1:
        return Err(ImporterError(f"expected exactly one bottom camera, found {len(src.cameras)}"))

    src_bottom = src.cameras[0]

    if len(src.heads) != 1:
        return Err(ImporterError(f"expected exactly one head, found {len(src.heads)}"))

    src_head = src.heads[0]

    if len(src_head.cameras) != 1:
        return Err(ImporterError(f"expected exactly one top camera, found {len(src_head.cameras)}"))

    src_top = src_head.cameras[0]

    match src_head.nozzles:
        case [src_left, src_right]:
            pass
        case [src_left]:
            log.warn("only one nozzle found, right nozzle will use default settings")
            src_right = opnp.schema.Nozzle.model_validate(
                {
                    "id": "right-nozzle",
                    "name": "right",
                    "head-offsets": opnp.schema.XYZR(
                        x=0,
                        y=0,
                        z=0,
                        rotation=0,
                        units="mm",
                    ),
                }
            )
        case _:
            return Err(ImporterError(f"expected one or two nozzles, found {len(src_head.nozzles)}"))

    return Ok((src, src_x, src_y, src_z, src_top, src_bottom, src_head, src_left, src_right))


def _apply_px_per_mm(src: opnp.schema.Camera, dst: pnptypes.CameraSettings):
    if (u := src.units_per_pixel) is not None and u.x != 0 and u.y != 0:
        dst.pixels_per_mm = 1 / ((u.x + u.y) / 2)


def _apply_controls(src: opnp.schema.Camera, dst: cameraio.CameraControlValues):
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


def import_project(cfg: opnp.Config, src: opnp.schema.Job) -> Result[projectspkg.Project, ImporterError]:
    job = jobpkg.Job()
    feeders = []

    if is_err(err := _import_parts(cfg, job)):
        return err

    for src_board_rec in src.boards:
        match _import_board(cfg, src_board_rec, job):
            case Err() as err:
                return err
            case Ok():
                pass

    assert cfg.machine is not None
    for src_feeder_rec in cfg.machine.photon_feeder_slots:
        match _import_photon_feeder(cfg, src_feeder_rec):
            case Err(err):
                log.warn(f"feeder slot {src_feeder_rec.address} could not be imported: {err.message}")
            case Ok(feeder):
                feeders.append(feeder)

    return Ok(
        projectspkg.Project(
            job=job,
            feeders=feeders,
        )
    )


def _import_parts(cfg: opnp.Config, dst_job: jobpkg.Job) -> Result[None, ImporterError]:
    for src_part in cfg.parts.values():
        if src_part.package_id is None:
            return Err(ImporterError(f"part {src_part.id} does not have a package"))

        if (src_pkg := cfg.packages.get(src_part.package_id)) is None:
            return Err(ImporterError(f"part {src_part.id} references unknown package {src_part.package_id}"))

        match src_pkg.body_width, src_pkg.body_height:
            case 0, 0 if src_pkg.pads:
                size = BBox2.create_combined(
                    *(
                        BBox2.create_center_and_size(
                            (p.x, p.y),
                            (p.width, p.height),
                        )
                        for p in src_pkg.pads
                    )
                ).size
            case float() as w, float() as h:
                size = Vec2(w, h)
            case _:
                size = Vec2(0, 0)

        jobpkg.Part(
            job=dst_job,
            name=src_part.id,
            thickness=src_part.height,
            size=size,
        )

    return Ok(None)


def _import_board(
    cfg: opnp.Config,
    src_rec: opnp.schema.JobBoard,
    dst_job: jobpkg.Job,
) -> Result[jobpkg.Board, ImporterError]:
    filename = Path(src_rec.file_name)
    name = filename.name.split(".")[0]

    if (src := cfg.boards.get(filename.name)) is None:
        return Err(ImporterError(f"board file {filename.name} not found"))

    brd = jobpkg.Board(
        job=dst_job,
        name=f"{name}{src_rec.id}",
    )

    brd.pose = BoardPose.create_from_position_and_rotation(
        position=Vec2(src_rec.location.x, src_rec.location.y),
        rotation=src_rec.location.rotation,
    )

    for src_placement in src.placements:
        position = Vec2(src_placement.location.x, src_placement.location.y)
        match src_placement.type:
            case "Fiducial":
                jobpkg.Fiducial(
                    board=brd,
                    name=src_placement.id,
                    position=position,
                )
            case "Placement":
                jobpkg.Placement(
                    board=brd,
                    name=src_placement.id,
                    position=position,
                    rotation=Angle(degrees=src_placement.location.rotation),
                    is_enabled=src_placement.enabled,
                    value=src_placement.part_id,
                )

    return Ok(brd)


def _import_photon_feeder(
    cfg: opnp.Config,
    src_rec: opnp.schema.PhotonFeederSlot,
) -> Result[feederspkg.PhotonFeeder, ImporterError]:
    if (src_loc := src_rec.location) is None:
        return Err(ImporterError("photon feeder slot is missing location"))

    position = Vec3(src_loc.x, src_loc.y, src_loc.z)

    if position == (0, 0, 0):
        return Err(ImporterError("photon feeder slot has invalid location (0, 0, 0)"))

    return Ok(
        feederspkg.PhotonFeeder(
            address=src_rec.address,
            name=f"photon:{src_rec.address}",
            position=position,
            part="todo",
            feed_distance_mm=0,
            is_enabled=False,
        )
    )
