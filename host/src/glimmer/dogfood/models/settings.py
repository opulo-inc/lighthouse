# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from pathlib import Path

import pydantic

from glimmer.cameraio.cameraio import CameraIOSettings
from glimmer.common import app_paths, logging
from glimmer.common.settings_file import SettingsFile
from glimmer.machineio.lumen_machineio import LumenMachineIOSettings
from glimmer.pnp.types import PickAndPlaceSettings

_DEFAULT_SETTINGS_PATH = app_paths.config() / "dogfood" / "settings.toml"


class Settings(pydantic.BaseModel):
    cameraio: CameraIOSettings = pydantic.Field(default_factory=CameraIOSettings)
    pnp: PickAndPlaceSettings = pydantic.Field(default_factory=PickAndPlaceSettings)
    machineio: LumenMachineIOSettings = pydantic.Field(default_factory=LumenMachineIOSettings)


def load_settings(path: Path | None = None) -> Settings:
    if path is None:
        path = _DEFAULT_SETTINGS_PATH

    log = logging.bind(prefix="settings")

    if not path.exists():
        msg = f"settings file does not exist: {path}"
        raise SettingsError(msg)

    log.info(f"loading settings from {path}...")

    settings_file = SettingsFile(path=path)
    settings = Settings()

    settings.cameraio, err = settings_file.get_section_as_model(model=CameraIOSettings, section="cameraio")
    if err:
        msg = f"missing [cameraio] settings in {path}"
        raise SettingsError(msg) from err

    settings.pnp, err = settings_file.get_section_as_model(model=PickAndPlaceSettings, section="pnp")
    if err:
        msg = f"missing [pnp] settings in {path}"
        raise SettingsError(msg) from err

    settings.machineio, err = settings_file.get_section_as_model(model=LumenMachineIOSettings, section="machineio")
    if err:
        msg = f"missing [machineio] settings in {path}"
        raise SettingsError(msg) from err

    log.success("finished loading settings")

    return settings


class SettingsError(Exception):
    """Base class for settings-related errors."""
