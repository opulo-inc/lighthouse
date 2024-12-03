# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Global Settings instance and method aliases, threadsafe and usable across the application."""

from pathlib import Path
from threading import Lock

from .settings import Settings, SettingsData, SettingsSection

_settings = Settings()
_lock = Lock()


def path() -> Path:
    return _settings.path


def load() -> SettingsData:
    with _lock:
        return _settings.load()


def save():
    with _lock:
        return _settings.save()


def get_section(name: str, default: SettingsSection | None = None) -> SettingsSection:
    with _lock:
        return _settings.get_section(name, default)


def set_section(name: str, section: SettingsSection, *, merge: bool = True) -> SettingsSection:
    with _lock:
        return _settings.set_section(name, section, merge=merge)
