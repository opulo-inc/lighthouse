# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, override

from ulid import ULID

from .ref import ImageOrRef, ImageRef


class ImageSaver(Protocol):
    def save(self, image: ImageOrRef) -> ImageRef: ...


@dataclass(kw_only=True, slots=True)
class ImageSaverStub(ImageSaver):
    count: int = 0

    @override
    def save(self, image) -> ImageRef:
        self.count += 1
        ulid = ULID.from_int(self.count)
        return ImageRef(
            ulid=ulid,
            path=Path(f"/stub_images/{self.count}.png"),
        )
