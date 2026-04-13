# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from glimmer.common import canvas2d
from glimmer.common.result import Err, Ok, Result

from .controls import Control
from .errors import Error

type Snapshot = canvas2d.IImageBitmap


@dataclass(kw_only=True, slots=True)
class Camera:
    name: str

    driver_details: str = field(default="")
    supports_streaming: bool = field(default=False)
    stream_status: Result[str, Error] | None = field(default=None)

    supports_controls: bool = field(default=False)
    controls: Sequence[Control] = field(default=())

    transforms: canvas2d.ImageTransforms = field(default_factory=canvas2d.ImageTransforms)

    last_snapshot: Snapshot | None = field(default=None, repr=False)

    @property
    def is_streaming(self) -> bool:
        match self.stream_status:
            case Ok():
                return True
            case Err() | None:
                return False

    @property
    def stream_url(self) -> str | None:
        match self.stream_status:
            case Ok(url):
                return url
            case Err() | None:
                return None
