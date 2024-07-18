# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from pathlib import Path
from typing import Any

import pydantic
from blinker import Signal

on_settings_changed = Signal("settings.changed")


class Settings(pydantic.BaseModel):
    sections: dict[str, dict[str, Any]]


def _load_from_string(string: str):
    return Settings.model_validate_json(string)


def _load_from_file(path: Path):
    if path.exists():
        contents = path.read_text()
        return _load_from_string(contents)

    return Settings(sections={})


class SettingsSubsystem:
    settings: Settings

    def __init__(self):
        super().__init__()
        self.settings = Settings(sections={})

    def load(self):
        self.settings = _load_from_file(Path("./settings.json"))
        _ = on_settings_changed.send(self, settings=self.settings)

    def save(self):
        raise NotImplementedError


def setup_subsystem(context):
    from .rpc import SettingsRPC

    subsystem = SettingsSubsystem()

    context.register_subsystem(SettingsSubsystem, subsystem)
    context.register_rpc(SettingsRPC(subsystem))
    context.on_started.connect(lambda _: subsystem.load(), weak=False)

    return subsystem


def use_settings_section(section_name: str, callback):
    def handler(sender, settings):
        section = settings.sections.get(section_name, {})
        callback(section)

    _ = on_settings_changed.connect(handler, weak=False)
