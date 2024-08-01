# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from pathlib import Path
from typing import Any

import pydantic

from glimmer.common import logging
from glimmer.common.fura import IServiceContext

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

    def get_section(self, name: str):
        return self.settings.sections.get(name, {})

    def set_section(self, name: str, section: dict[str, Any], *, merge: bool = True):
        if not merge:
            dst = section
        else:
            dst = self.get_section(name)
            for k, v in section.items():
                dst[k] = v

        self.settings.sections[name] = dst
        self.save()

        return dst

    def load(self):
        self.settings = _load_from_file(_SETTINGS_JSON_PATH)
        log.success("loaded", path=str(_SETTINGS_JSON_PATH))
        self._notify_state_changed()

    def save(self):
        _save_to_file(self.settings, _SETTINGS_JSON_PATH)

        log.success("saved", path=str(_SETTINGS_JSON_PATH))
        self._notify_state_changed()


def setup_subsystem(context: IServiceContext):
    subsystem = SettingsSubsystem(context)

    context.listen("on_started", lambda: subsystem.load())

    context.register_command("settings.get", lambda: subsystem.settings.sections)
    context.register_command("settings.get_section", subsystem.get_section)
    context.register_command("settings.set_section", subsystem.set_section)


def use_settings_section(section_name: str, callback):
    def handle_settings_changed(settings):
        section = settings.sections.get(section_name, {})
        callback(section)

    return "settings.on_changed", handle_settings_changed
