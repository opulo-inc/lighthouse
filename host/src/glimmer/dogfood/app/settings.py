# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from dataclasses import dataclass, field
from pathlib import Path

from glimmer.cameraio.cameraio import CameraIOSettings
from glimmer.common import app_paths, logging
from glimmer.common.settings_file import SettingsFile
from glimmer.machineio.lumen_machineio import LumenMachineIOSettings
from glimmer.pnp.types import PickAndPlaceSettings

_DEFAULT_CONFIG_PATH = app_paths.config() / "dogfood"
_DEFAULT_STATE_PATH = app_paths.state() / "dogfood"
_DEFAULT_SETTINGS_FILE = "settings.toml"


@dataclass(kw_only=True, frozen=True, slots=True)
class Settings:
    config_path: Path = field(default=_DEFAULT_CONFIG_PATH)
    settings_file: Path = field(default=_DEFAULT_CONFIG_PATH / _DEFAULT_SETTINGS_FILE)
    state_path: Path = field(default=_DEFAULT_STATE_PATH)

    cameraio: CameraIOSettings = field(default_factory=CameraIOSettings)
    pnp: PickAndPlaceSettings = field(default_factory=PickAndPlaceSettings)
    machineio: LumenMachineIOSettings = field(default_factory=LumenMachineIOSettings)


def load_settings(config_path: Path | None = None) -> Settings:
    if config_path is None:
        config_path = _DEFAULT_CONFIG_PATH

    log = logging.bind(prefix="settings")

    settings_file = config_path / _DEFAULT_SETTINGS_FILE

    if not settings_file.exists():
        msg = f"settings file does not exist: {settings_file}"
        raise SettingsError(msg)

    log.info(f"loading settings from {settings_file}...")

    reader = SettingsFile(path=settings_file)

    cameraio, err = reader.get_section_as_model(model=CameraIOSettings, section="cameraio")
    if err:
        msg = f"missing [cameraio] settings in {settings_file}"
        raise SettingsError(msg) from err

    pnp, err = reader.get_section_as_model(model=PickAndPlaceSettings, section="pnp")
    if err:
        msg = f"missing [pnp] settings in {settings_file}"
        raise SettingsError(msg) from err

    machineio, err = reader.get_section_as_model(model=LumenMachineIOSettings, section="machineio")
    if err:
        msg = f"missing [machineio] settings in {settings_file}"
        raise SettingsError(msg) from err

    log.success("finished loading settings")

    return Settings(
        config_path=config_path,
        settings_file=settings_file,
        cameraio=cameraio,
        pnp=pnp,
        machineio=machineio,
    )


class SettingsError(Exception):
    """Base class for settings-related errors."""
