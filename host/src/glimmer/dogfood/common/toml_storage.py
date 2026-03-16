# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, Protocol

import tomlkit
from pydantic import BaseModel

from glimmer.common import logging
from glimmer.common.background import Scheduler

_log = logging.named("toml_storage")


class IConverter[T, S: BaseModel](Protocol):
    def to_schema(self, value: T) -> S: ...
    def from_schema(self, schema: S) -> T: ...


@dataclass(repr=False, slots=True)
class Storage[T, S: BaseModel]:
    schema: Final[type[S]]
    converter: Final[IConverter[T, S]]

    path: Final[Path]
    scheduler: Final[Scheduler | None] = field(default=None, kw_only=True)

    def load(self) -> T:
        return self.converter.from_schema(
            load(
                self.path,
                self.schema,
            )
        )

    def save(self, value: T):
        converted = self.converter.to_schema(value)
        if self.scheduler is not None:
            self.scheduler.spawn(save, schema=converted, dest=self.path)
        else:
            save(schema=converted, dest=self.path)


def save(schema: BaseModel, dest: Path):
    data = schema.model_dump()
    with dest.open("w") as fh:
        tomlkit.dump(data, fh)
    _log.success(f"saved '{dest}'")


def load[S: BaseModel](source: Path, schema: type[S]) -> S:
    with source.open("r") as fh:
        data = tomlkit.load(fh)

    _log.success(f"loaded '{source}'")

    data = data.unwrap()
    return schema.model_validate(data)
