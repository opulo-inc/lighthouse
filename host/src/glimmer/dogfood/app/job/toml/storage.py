# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Final

from glimmer.dogfood.app.job import models as m
from glimmer.dogfood.common import toml

from . import converters

type Encoder = toml.Encoder[m.Job]
type Decoder = toml.Decoder[m.Job]

encoder: Final = toml.Encoder(converter=converters.Converter())
decoder: Final = toml.Decoder(converter=converters.Converter())


def create_encoder() -> Encoder:
    return toml.Encoder(converter=converters.Converter())


def create_decoder() -> Decoder:
    return toml.Decoder(converter=converters.Converter())
