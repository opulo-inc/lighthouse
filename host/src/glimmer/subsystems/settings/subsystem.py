# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

import pydantic

from glimmer.common import logging
from glimmer.common.aio.types import AsyncFunction
from glimmer.common.fura import IWorkerContext
from glimmer.common.fura.async_worker import AsyncWorkerContext
from glimmer.common.threading.promise import Promise

_SETTINGS_JSON_PATH = Path("./settings.json")

log = logging.bind(prefix="settings")


type SettingsSection = dict[str, Any]


class Settings(pydantic.BaseModel):
    sections: dict[str, SettingsSection]


def _load_from_string(string: str) -> Settings:
    return Settings.model_validate_json(string)


def _load_from_file(path: Path) -> Settings:
    if path.exists():
        contents = path.read_text()
        return _load_from_string(contents)

    return Settings(sections={})


def _save_to_file(settings: Settings, path: Path):
    encoded = settings.model_dump_json(indent=2)
    _ = path.write_text(encoded)


class SettingsSubsystem:
    settings: Settings

    def __init__(self, context: IWorkerContext):
        super().__init__()
        self.context = context
        self.settings = Settings(sections={})

    def _notify_state_changed(self):
        self.context.fire_event("settings.on_changed", self.settings)

    def get_section(self, name: str) -> SettingsSection:
        return self.settings.sections.get(name, {})

    def set_section(self, name: str, section: SettingsSection, *, merge: bool = True) -> SettingsSection:
        # If this didn't actually change anything, don't bother saving the file and notifying listeners.
        if self.get_section(name) == section:
            return section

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
        # TODO: Limit how often the flushing settings to the actual file happens, since we don't want to thrash the
        # poor Raspberry Pi SD card.
        _save_to_file(self.settings, _SETTINGS_JSON_PATH)

        log.success("saved", path=str(_SETTINGS_JSON_PATH))
        self._notify_state_changed()


def setup_subsystem(context: IWorkerContext):
    subsystem = SettingsSubsystem(context)

    context.listen("on_started", lambda: subsystem.load())

    context.register_command("settings.get", lambda: subsystem.settings.sections)
    context.register_command("settings.get_section", subsystem.get_section)
    context.register_command("settings.set_section", subsystem.set_section)


def use_settings_section(context: IWorkerContext, name: str) -> tuple[UseSectionListener, UseSectionSetter]:
    def listen(callback):
        def handle_settings_changed(settings):
            section = settings.sections.get(name, {})
            callback(section)

        context.listen("settings.on_changed", handle_settings_changed)

    def set_section(section: SettingsSection):
        return context.execute_command("settings.set_section", name, section)

    return listen, set_section


class UseSectionListener(Protocol):
    def __call__(self, callback: Callable[[SettingsSection], Any]) -> None: ...


class UseSectionSetter(Protocol):
    def __call__(self, section: SettingsSection) -> Promise[SettingsSection]: ...


def async_use_settings_section(
    context: AsyncWorkerContext, name: str
) -> tuple[AsyncUseSectionListener, UseSectionSetter]:
    lock = asyncio.Lock()

    def listen(callback):
        async def handle_settings_changed(settings):
            section = settings.sections.get(name, {})
            async with lock:
                await callback(section)

        context.listen("settings.on_changed", handle_settings_changed)

    def set_section(section: SettingsSection):
        return context.execute_command("settings.set_section", name, section)

    return listen, set_section


class AsyncUseSectionListener(Protocol):
    def __call__(self, callback: AsyncFunction[[SettingsSection], Any]) -> None: ...
