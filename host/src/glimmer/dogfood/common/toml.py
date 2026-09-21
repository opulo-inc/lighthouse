# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Typed encoders/decoders for TOML.

Largely follows msgspec's API patterns:
- https://jcristharif.com/msgspec/api.html#toml

"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import IO, Any, Final, Protocol, cast, override

import pydantic
import tomlkit

from glimmer.common import io_ext, logging
from glimmer.common.dataclasses_ext import DataclassInstance

_log = logging.named("toml")


class IConverter[T](Protocol):
    def destructure(self, value: T) -> Any: ...
    def restructure(self, data: Any) -> T: ...


@dataclass(repr=False, slots=True, frozen=True)
class SchemaConverter[T: pydantic.BaseModel](IConverter[T]):
    schema: Final[type[T]]

    @override
    def destructure(self, value):
        return value.model_dump(exclude_none=True)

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
        return self.type_adapter.dump_python(value, exclude_none=True)

    @override
    def restructure(self, data) -> T:
        return self.type_adapter.validate_python(data)


@dataclass(repr=False, slots=True)
class Encoder[T]:
    converter: Final[IConverter[T]]

    def encode(self, value: T) -> str:
        destructured = self.converter.destructure(value)
        return tomlkit.dumps(destructured)

    def encode_to(self, value: T, dest: io_ext.WriterDestination):
        destructured = self.converter.destructure(value)

        with io_ext.create_writer(dest, mode="w") as fh:
            tomlkit.dump(destructured, cast(IO, fh))

        _log.success(f"saved '{io_ext.friendly_name(dest)}'")


@dataclass(repr=False, slots=True)
class Decoder[T]:
    converter: Final[IConverter[T]]

    def decode(self, data: str) -> T:
        loaded = tomlkit.loads(data)
        return self.converter.restructure(loaded.unwrap())

    def decode_from(self, source: io_ext.ReaderSource) -> T:
        with io_ext.create_reader(source, mode="r") as fh:
            data = tomlkit.load(cast(IO, fh))

        restructured = self.converter.restructure(data.unwrap())

        _log.info(f"loaded '{io_ext.friendly_name(source)}'")

        return restructured
