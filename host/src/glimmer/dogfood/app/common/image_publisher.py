# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Final, Protocol, override

from glimmer.vision.timeline import ImageOrSupportsToImage


class IImagePublisher(Protocol):
    def get_image_url(self, image: ImageOrSupportsToImage | None) -> str | None: ...
    def publish_image(self, image: ImageOrSupportsToImage | None) -> str | None: ...


class NullImagePublisher(IImagePublisher):
    @override
    def get_image_url(self, image):
        return None

    @override
    def publish_image(self, image):
        return None


NULL_IMAGE_PUBLISHER: Final = NullImagePublisher()
