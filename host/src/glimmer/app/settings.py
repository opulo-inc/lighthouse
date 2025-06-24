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

# _DEFAULT_SETTINGS_PATH = Path("./settings.toml") if "PYTEST_VERSION" not in os.environ else Path("./settings-test.toml")
_DEFAULT_SETTINGS_PATH = app_paths.config() / "dogfood" / "settings.toml"


class GlimmerSettings(pydantic.BaseModel):
    cameraio: CameraIOSettings = pydantic.Field(default_factory=CameraIOSettings)
    pnp: PickAndPlaceSettings = pydantic.Field(default_factory=PickAndPlaceSettings)
    machineio: LumenMachineIOSettings = pydantic.Field(default_factory=LumenMachineIOSettings)


def load_settings(path: Path | None = None):
    if path is None:
        path = _DEFAULT_SETTINGS_PATH

    log = logging.bind(prefix="settings")

    log.info(f"loading settings from {path}...")

    settings_file = SettingsFile(path=path)
    settings = GlimmerSettings()

    settings.cameraio, err = settings_file.get_section_as_model(model=CameraIOSettings, section="cameraio")
    if err:
        log.error("couldn't load [cameraio] settings, using defaults", err=err)

    settings.pnp, err = settings_file.get_section_as_model(model=PickAndPlaceSettings, section="pnp")
    if err:
        log.error("couldn't load [pnp] settings, using defaults", err=err)

    settings.machineio, err = settings_file.get_section_as_model(model=LumenMachineIOSettings, section="machineio")
    if err:
        log.error("couldn't load [machineio] settings, using defaults", err=err)

    log.success("finished loading settings")

    return settings
