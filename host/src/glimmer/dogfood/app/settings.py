# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from copy import replace
from dataclasses import dataclass, field
from pathlib import Path

from glimmer.cameraio.cameraio import CameraIOSettings
from glimmer.common import app_paths, logging
from glimmer.dogfood.common import toml
from glimmer.machineio.lumen_machineio import LumenMachineIOSettings
from glimmer.pnp.types import PickAndPlaceSettings

_DEFAULT_CONFIG_PATH = app_paths.config() / "dogfood"
_DEFAULT_STATE_PATH = app_paths.state() / "dogfood"
_DEFAULT_SETTINGS_FILE = _DEFAULT_CONFIG_PATH / "settings.toml"


@dataclass(kw_only=True, frozen=True, slots=True)
class Settings:
    settings_file: Path = field(default=_DEFAULT_SETTINGS_FILE)
    config_path: Path = field(default=_DEFAULT_CONFIG_PATH)
    state_path: Path = field(default=_DEFAULT_STATE_PATH)

    cameraio: CameraIOSettings = field(default_factory=CameraIOSettings)
    pnp: PickAndPlaceSettings = field(default_factory=PickAndPlaceSettings)
    machineio: LumenMachineIOSettings = field(default_factory=LumenMachineIOSettings)


class SettingsError(Exception):
    """Base class for settings-related errors."""


def load_settings(settings_file: Path | None = None) -> Settings:
    log = logging.named("settings")

    if settings_file is None:
        settings_file = _DEFAULT_SETTINGS_FILE

    if not settings_file.exists():
        msg = f"settings file does not exist: {settings_file}"
        raise SettingsError(msg)

    if not settings_file.is_file():
        msg = f"settings file is not a file: {settings_file}"
        raise SettingsError(msg)

    log.info(f"loading settings from {settings_file}...")

    decoder = toml.Decoder(converter=toml.DataclassConverter(Settings))

    try:
        settings = decoder.decode_from(settings_file)

    except Exception as err:
        msg = f"failed to decode settings from {settings_file}"
        raise SettingsError(msg) from err

    log.success("finished loading settings")

    settings = replace(
        settings,
        settings_file=settings_file,
    )

    return settings
