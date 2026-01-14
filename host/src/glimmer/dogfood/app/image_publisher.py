# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.cameraio.cameraio import ICameraIO
from glimmer.common import logging
from glimmer.common.canvas2d import IImageBitmap, SupportsToImage
from glimmer.vision.timeline import ImageOrSupportsToImage


class IService(Protocol):
    def publish_image(self, image: ImageOrSupportsToImage | None) -> str | None: ...


@dataclass(slots=True)
class StubService(IService):
    last_image: ImageOrSupportsToImage | None = None
    unique_count: int = 0

    @override
    def publish_image(self, image):
        if image != self.last_image:
            self.unique_count += 1

        self.last_image = image

        if image is None:
            return None

        return f"stub://{self.unique_count:03n}.jpg"


@dataclass(slots=True)
class Service(IService):
    cameraio: ICameraIO
    last_image: ImageOrSupportsToImage | None = None

    _log: logging.Logger = field(init=False, repr=False, default_factory=lambda: logging.prefix("app.image_publisher"))

    @override
    def publish_image(self, image):
        if image is None:
            return None

        last = self.last_image
        url = self.cameraio.get_vision_snapshot_url()

        if image is last:
            return url

        self.last_image = image

        match image:
            case IImageBitmap():
                pass
            case SupportsToImage():
                image = image.to_image()

        self.cameraio.set_vision_snapshot(image)

        self._log.info(f"published image {image!r} to cameraio at {url}")

        return url
