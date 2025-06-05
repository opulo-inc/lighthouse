# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping, MutableMapping
from pathlib import Path
from typing import Any, Final

import pydantic
import tomlkit
import tomlkit.exceptions
import tomlkit.items
from loglady import Logger

from glimmer.common import logging
from glimmer.common.pydantic_ext import model_validate_default

type SettingsSection = tomlkit.items.Table
type SettingsSectionLike = SettingsSection | Mapping[str, Any]
type SettingsData = tomlkit.TOMLDocument


class MissingType:
    pass


MISSING: Final[MissingType] = MissingType()


class SettingsFile:
    def __init__(self, path: Path):
        super().__init__()
        self.path = path
        self._log = logging.bind(prefix="settings")
        self._data: SettingsData = tomlkit.document()
        self._loaded = False

    def load(self):
        self._data = _load_from_file(self.path, self._log)
        self._loaded = True
        return self._data

    def save(self):
        if not self._loaded:
            self.load()

        # TODO: Limit how often the flushing settings to the actual file happens, since we don't want to thrash the
        # poor Raspberry Pi SD card.
        _save_to_file(self._data, self.path, self._log)

    def get_section(self, name: str, default: SettingsSectionLike | MissingType = MISSING) -> SettingsSection:
        if not self._loaded:
            self.load()

        result = self._data.get(name, default)
        if result is MISSING:
            raise SettingsSectionNotFoundError(name)

        return _ensure_table(result)

    def update_section(self, name: str, section: SettingsSectionLike) -> SettingsSection:
        if not self._loaded:
            self.load()

        section = _ensure_table(section)
        current = self.get_section(name, tomlkit.table())

        # If this didn't actually change anything, don't bother saving the file.
        if current == section:
            return _ensure_table(section)

        current.update(section)

        self._data[name] = _strip_none(current)
        self.save()

        return section

    def replace_section(self, name: str, section: SettingsSectionLike) -> SettingsSection:
        if not self._loaded:
            self.load()

        section = _ensure_table(section)

        self._data[name] = _strip_none(section)
        self.save()

        return section

    def get_section_as_model[T: pydantic.BaseModel](
        self,
        *,
        section: str,
        model: type[T],
        default: T | MissingType = MISSING,
    ) -> tuple[T, pydantic.ValidationError | None]:
        default_data = {} if default is not MISSING else MISSING
        data = self.get_section(section, default_data).unwrap()

        if isinstance(default, MissingType):
            return model.model_validate(data), None

        return model_validate_default(model, data, default)

    def update_section_from_model(
        self,
        *,
        section: str,
        value: pydantic.BaseModel,
    ) -> SettingsSection:
        data = value.model_dump(mode="json", exclude_none=True)
        return self.update_section(section, data)


class SettingsError(Exception):
    pass


class SettingsSectionNotFoundError(SettingsError):
    def __init__(self, section):
        super().__init__(f"{section} not in settings")


class SettingsLoadError(SettingsError):
    def __init__(self, path, reason):
        super().__init__(f"could not load settings from {path}: {reason}")


class SettingsSaveError(SettingsError):
    def __init__(self, path):
        super().__init__(f"could save settings to {path}")


def _ensure_table(value: Mapping[str, Any] | tomlkit.items.Table | None) -> tomlkit.items.Table:
    if value is None:
        return tomlkit.table()

    if isinstance(value, tomlkit.items.Table):
        return value

    table = tomlkit.table()
    table.update(value)
    return table


def _strip_none(value: MutableMapping[str, Any]) -> MutableMapping[str, Any]:
    for k in list(value.keys()):
        v = value[k]
        if v is None:
            del value[k]
        if isinstance(v, MutableMapping):
            value[k] = _strip_none(v)
    return value


def _load_from_file(path: Path, log: Logger) -> SettingsData:
    if not path.exists():
        log.warning(f"{path} doesn't exist, using empty settings")
        return tomlkit.document()

    try:
        contents = path.read_text()
        result = tomlkit.loads(contents)

    except FileNotFoundError as err:
        log.error(f"couldn't load from {path}, file not found even though it passed .exists()?")
        raise SettingsLoadError(path, "file not found") from err

    except OSError as err:
        log.error(f"couldn't load from {path}, saw", err=err)
        raise SettingsLoadError(path, err.strerror) from err

    except tomlkit.exceptions.ParseError as err:
        log.error(f"couldn't load from {path}, invalid syntax", err=err)
        raise SettingsLoadError(path, "invalid syntax") from err

    else:
        log.success(f"loaded from {path}")
        return result


def _save_to_file(data: SettingsData, path: Path, log: Logger):
    encoded = tomlkit.dumps(data)
    _ = path.write_text(encoded)
    log.success(f"saved to {path}")
