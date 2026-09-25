# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final, override

import pydantic

from glimmer.dogfood.common import toml

from . import model as m

type Encoder = toml.Encoder[m.FullSettings]
type Decoder = toml.Decoder[m.FullSettings]


@dataclass(frozen=True)
class _Converter(toml.IConverter[m.FullSettings]):
    type_adapter: pydantic.TypeAdapter = field(
        init=False,
        default_factory=lambda: pydantic.TypeAdapter(
            m.FullSettings,
        ),
    )

    @override
    def destructure(self, value):
        return self.type_adapter.dump_python(
            value,
            exclude_none=True,
            exclude_defaults=True,
            exclude_unset=False,
            exclude_computed_fields=True,
        )

    @override
    def restructure(self, data):
        return self.type_adapter.validate_python(
            data,
            extra="ignore",
        )


encoder: Final[Encoder] = toml.Encoder(converter=_Converter())
decoder: Final[Decoder] = toml.Decoder(converter=_Converter())
