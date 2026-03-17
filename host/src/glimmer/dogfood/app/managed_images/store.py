# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, final, override

from ulid import ULID

from .ref import Image, ImageOrRef, ImageRef


class SupportsReadImage(Protocol):
    def list_images(self) -> Sequence[ImageRef]: ...
    def get_image_ref(self, ulid: ULID | str) -> ImageRef: ...
    def get_image(self, ref: ImageRef) -> Image: ...
    def peek_image(self, ref: ImageRef) -> Image | None: ...


class SupportsSaveImage(Protocol):
    """Protocol for stores that support saving images, but don't necessarily support listing or retrieving them."""

    def save_image(self, image: ImageOrRef) -> ImageRef: ...


class IStore(SupportsReadImage, SupportsSaveImage, Protocol):
    def clean_all(self) -> None: ...


@final
@dataclass(slots=True, kw_only=True, repr=False)
class SupportsSaveImageStub(SupportsSaveImage):
    """A stub implementation of SupportsSaveImage that generates sequential, stable image refs but otherwise does nothing."""

    count: int = 0

    @override
    def save_image(self, image):
        self.count += 1
        ulid = ULID.from_int(self.count)
        return ImageRef(
            ulid=ulid,
            path=Path(f"/stub_images/{self.count}.png"),
        )
