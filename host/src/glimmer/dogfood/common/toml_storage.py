# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final, Protocol, override

import pydantic
import tomlkit

from glimmer.common import logging
from glimmer.common.background import Scheduler
from glimmer.common.dataclasses_ext import DataclassInstance

from .datastore import DoesNotExistError

_log = logging.named("toml_storage")


class IConverter[T](Protocol):
    def destructure(self, value: T) -> Any: ...
    def restructure(self, data: Any) -> T: ...


@dataclass(repr=False, slots=True, frozen=True)
class SchemaConverter[T: pydantic.BaseModel](IConverter[T]):
    schema: Final[type[T]]

    @override
    def destructure(self, value):
        return value.model_dump()

    @override
    def restructure(self, data) -> T:
        return self.schema.model_validate(data)


@dataclass(repr=False, slots=True, frozen=True)
class DataclassConverter[T: DataclassInstance](IConverter[T]):
    cls: Final[type[T]]

    type_adapter: pydantic.TypeAdapter = field(init=False)

    def __post_init__(self):
        object.__setattr__(self, "type_adapter", pydantic.TypeAdapter(self.cls))

    @override
    def destructure(self, value):
        return self.type_adapter.dump_python(value)

    @override
    def restructure(self, data) -> T:
        return self.type_adapter.validate_python(data)


@dataclass(repr=False, slots=True)
class Storage[T]:
    converter: Final[IConverter[T]]

    path: Final[Path]
    scheduler: Final[Scheduler | None] = field(default=None, kw_only=True)

    def load(self, default: T | None = None) -> T:
        source = self.path

        if not source.exists() or not source.is_file():
            if default is not None:
                return default

            msg = f"file '{source}' does not exist"
            raise DoesNotExistError(msg)

        with source.open("r") as fh:
            data = tomlkit.load(fh)

        restructured = self.converter.restructure(data.unwrap())

        _log.info(f"loaded `{source}`")

        return restructured

    def save(self, value: T):
        destructured = self.converter.destructure(value)

        if self.scheduler is not None:
            self.scheduler.spawn(self._save, destructured)
        else:
            self._save(destructured)

    def _save(self, destructured: Any):
        with self.path.open("w") as fh:
            tomlkit.dump(destructured, fh)

        _log.success(f"saved '{self.path}'")
