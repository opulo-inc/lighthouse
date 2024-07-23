# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from pathlib import Path
from typing import Any

import pydantic

from glimmer.app.registry import REGISTRY
from glimmer.common import logging
from glimmer.common.fura import IServiceContext
from glimmer.subsystems.rpc.subsystem import RPCServerSubsystem

log = logging.bind(prefix="settings")


class Settings(pydantic.BaseModel):
    sections: dict[str, dict[str, Any]]


def _load_from_string(string: str):
    return Settings.model_validate_json(string)


def _load_from_file(path: Path):
    if path.exists():
        contents = path.read_text()
        return _load_from_string(contents)

    return Settings(sections={})


def _save_to_file(settings: Settings, path: Path):
    encoded = settings.model_dump_json()
    _ = path.write_text(encoded)


_SETTINGS_JSON_PATH = Path("./settings.json")


class SettingsSubsystem:
    settings: Settings

    def __init__(self, context: IServiceContext):
        super().__init__()
        self.context = context
        self.settings = Settings(sections={})

    def _notify_state_changed(self):
        self.context.fire_event("settings.on_changed", self.settings)

    def load(self):
        self.settings = _load_from_file(_SETTINGS_JSON_PATH)
        log.success("settings loaded", path=str(_SETTINGS_JSON_PATH))
        self._notify_state_changed()

    def save(self, settings: Settings):
        # Merge sections so it's possible to submit a partial collection of settings.
        for k, v in settings.sections.items():
            self.settings.sections[k] = v

        _save_to_file(self.settings, _SETTINGS_JSON_PATH)

        log.success("settings saved", path=str(_SETTINGS_JSON_PATH))
        self._notify_state_changed()


def setup_subsystem(context: IServiceContext):
    from .rpc import SettingsRPC

    subsystem = SettingsSubsystem(context)

    context.listen("on_started", lambda: subsystem.load())

    context.register_command("settings.get", lambda: subsystem.settings)
    context.register_command("settings.set", lambda settings: subsystem.save(settings))

    # TODO: This should change once I figure out how RPCs should work.
    REGISTRY.get(RPCServerSubsystem).register(SettingsRPC(context))

    return subsystem


def use_settings_section(section_name: str, callback):
    def handle_settings_changed(settings):
        section = settings.sections.get(section_name, {})
        callback(section)

    return "settings.on_changed", handle_settings_changed
