# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from ulid import ULID

from glimmer.common import protocol_stub as pstub

from .ref import ImageOrRef, ImageRef


class ImageSaver(Protocol):
    def save(self, image: ImageOrRef) -> ImageRef: ...


def create_image_saver_stub() -> ImageSaver:
    stub = pstub.create(ImageSaver)
    pstub.method(stub.save).side_effect = lambda image: ImageRef(
        ulid=ULID(),
        path=Path(f"/stub/{id(image)}.png"),
        base_url="/stub_images",
    )
    return stub
