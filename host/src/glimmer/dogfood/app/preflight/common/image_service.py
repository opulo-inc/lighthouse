# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Final, Protocol, override

from glimmer.vision.timeline import ImageOrSupportsToImage


class IImageService(Protocol):
    def publish_image(self, image: ImageOrSupportsToImage | None) -> str | None: ...


class ImageServiceStub(IImageService):
    published_image_: ImageOrSupportsToImage | None = None

    @override
    def publish_image(self, image):
        self.published_image_ = image
        return ":stub:" if image is not None else None


class NullImageService(IImageService):
    @override
    def publish_image(self, image):
        return None


NULL_IMAGE_SERVICE: Final = NullImageService()
