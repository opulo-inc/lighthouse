# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from loglady import Logger

from glimmer.common import logging

_DEFAULT_SETTINGS_PATH = Path("./settings.json")

type SettingsSection = dict[str, Any]
type SettingsData = dict[str, SettingsSection]


class Settings:
    def __init__(self, path: Path = _DEFAULT_SETTINGS_PATH):
        super().__init__()
        self.path = path
        self._log = logging.bind(prefix="settings")
        self._data = {}
        self._loaded = False

    def load(self):
        self._data = _load_from_file(self.path, self._log)
        self._loaded = True
        return self._data

    def save(self):
        # TODO: Limit how often the flushing settings to the actual file happens, since we don't want to thrash the
        # poor Raspberry Pi SD card.
        _save_to_file(self._data, self.path)
        self._log.success("saved", path=str(self.path))

    def get_section(self, name: str, default: SettingsSection | None = None) -> SettingsSection:
        if not self._loaded:
            self.load()

        result = self._data.get(name, None)
        if result is None:
            if default is None:
                raise SettingsSectionError(name)
            result = default
        return result

    def set_section(self, name: str, section: SettingsSection, *, merge: bool = True) -> SettingsSection:
        # If this didn't actually change anything, don't bother saving the file.
        if self.get_section(name, {}) == section:
            return section

        if merge:
            current = self.get_section(name, {})
            if current:
                section = current | section

        self._data[name] = section
        self.save()

        return section


class SettingsError(Exception):
    pass


class SettingsSectionError(SettingsError):
    def __init__(self, section):
        super().__init__(f"{section} not in settings")


class SettingsLoadError(SettingsError):
    def __init__(self, path, reason):
        super().__init__(f"could not load settings from {path}: {reason}")


class SettingsSaveError(SettingsError):
    def __init__(self, path):
        super().__init__(f"could save settings to {path}")


def _load_from_file(path: Path, log: Logger) -> SettingsData:
    if not path.exists():
        log.warning(f"{path} doesn't exist, using empty settings")
        return {}

    try:
        contents = path.read_text()
        result = json.loads(contents)

    except FileNotFoundError as err:
        log.error(f"couldn't load from {path}, file not found even though it passed .exists()?")
        raise SettingsLoadError(path, "file not found") from err

    except OSError as err:
        log.error(f"couldn't load from {path}, saw", err=err)
        raise SettingsLoadError(path, err.strerror) from err

    except json.JSONDecodeError as err:
        log.error(f"couldn't load from {path}, invalid json", err=err)
        raise SettingsLoadError(path, "invalid json") from err

    else:
        log.success(f"loaded from {path}")
        return result


def _save_to_file(data: SettingsData, path: Path):
    encoded = json.dumps(data, indent=2)
    _ = path.write_text(encoded)
