# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Global Settings instance and method aliases, threadsafe and usable across the application."""

from pathlib import Path
from threading import RLock

import pydantic

from . import pydantic as pydantic_helpers
from .settings import Settings, SettingsData, SettingsSection, SettingsSectionLike

_settings = None
_lock = RLock()


def _get_settings() -> Settings:
    global _settings  # noqa: PLW0603
    with _lock:
        if _settings is None:
            _settings = Settings()
        return _settings


def path() -> Path:
    return _get_settings().path


def load() -> SettingsData:
    with _lock:
        return _get_settings().load()


def save():
    with _lock:
        return _get_settings().save()


def get_section(name: str, default: SettingsSectionLike | None = None) -> SettingsSection:
    with _lock:
        return _get_settings().get_section(name, default)


def update_section(name: str, section: SettingsSectionLike) -> SettingsSection:
    with _lock:
        return _get_settings().update_section(name, section)


def replace_section(name: str, section: SettingsSectionLike) -> SettingsSection:
    with _lock:
        return _get_settings().replace_section(name, section)


def get_section_as_model[T: pydantic.BaseModel](
    model_t: type[T],
    *,
    default: T | None = None,
    section: str | None = None,
) -> tuple[T, pydantic.ValidationError | None]:
    with _lock:
        return pydantic_helpers.get_section_as_model(
            _get_settings(),
            model_t,
            default=default,
            section=section,
        )


def update_section_from_model(
    value: pydantic.BaseModel,
    *,
    section: str | None = None,
) -> SettingsSection:
    with _lock:
        return pydantic_helpers.update_section_from_model(
            _get_settings(),
            value,
            section=section,
        )
