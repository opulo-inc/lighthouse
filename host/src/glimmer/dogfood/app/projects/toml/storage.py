# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Final

from glimmer.dogfood.app.projects.model import Project
from glimmer.dogfood.common import toml

from . import converters

type Encoder = toml.Encoder[Project]
type Decoder = toml.Decoder[Project]

encoder: Final[Encoder] = toml.Encoder(converter=converters.Converter())
decoder: Final[Decoder] = toml.Decoder(converter=converters.Converter())
