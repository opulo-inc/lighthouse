# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path

import tomlkit

from glimmer.dogfood.app import job as jobpkg
from glimmer.dogfood.app import settings as settingspkg

_job_encoder = jobpkg.toml.create_encoder()


def save_job(path: Path | str, job: jobpkg.Job):
    path = Path(path)

    _job_encoder.encode_to(job, path)

    with path.open("a") as f:
        f.write("""
#
# TODO: You must configure feeders manually. Use the template below as a starting point, repeat for each feeder.
#
# [[feeders]]
# name = "photon:1"
# photon_address = 1
# is_enabled = true
# pick_xyz = [50, 100, 5]
# part_name = "R-0805-330R"
# feed_distance_mm = 4.0
""")


def save_settings(path: Path | str, settings: settingspkg.Settings):
    with Path(path).open("w") as f:
        f.write(_settings_to_toml(settings))


def _settings_to_toml(settings: settingspkg.Settings) -> str:
    return tomlkit.dumps(_settings_to_dict(settings))


def _settings_to_dict(settings: settingspkg.Settings):
    # TODO: Eventually App's settings module should be able to handle serializing its own settings, but for the time being
    # this works well enough.
    camera_exclude = {
        "transforms": {"matrix", "is_default"},
        "config": {
            "desired_fps",
            "resolution",
            "format",
            "min_frame_size",
            "quality",
            "device_timeout",
            "device_error_delay",
            "verbose",
            "summary",
            "persistent",
        },
        "controls": {"other"},
    }

    return dict(
        machineio=settings.machineio.model_dump(
            mode="json",
            exclude_none=True,
            # NOTE: Right now none of these are getting pulled over from OpenPnP.
            exclude={"motion"},
        ),
        cameraio=settings.cameraio.model_dump(
            mode="json",
            exclude_none=True,
            exclude={
                "top": camera_exclude,
                "bottom": camera_exclude,
            },
        ),
        pnp=settings.pnp.model_dump(
            mode="json",
            exclude_none=True,
            exclude={
                "top_camera": {
                    "focal_plane_z",
                }
            },
        ),
    )
