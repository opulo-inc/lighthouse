# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Final

from glimmer.dogfood.common import toml

from . import model as m

type Encoder = toml.Encoder[m.Calibration]
type Decoder = toml.Decoder[m.Calibration]

encoder: Final[Encoder] = toml.Encoder(converter=toml.DataclassConverter(m.Calibration))
decoder: Final[Decoder] = toml.Decoder(converter=toml.DataclassConverter(m.Calibration))
