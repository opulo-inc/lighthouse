# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from dataclasses import dataclass, field
from typing import Final, override

from glimmer.cameraio import ICameraIO
from glimmer.common import logging
from glimmer.common.canvas2d import IImageBitmap, SupportsToImage
from glimmer.dogfood.app.common.image_publisher import IImagePublisher


@dataclass(slots=True, kw_only=True)
class CameraIOImagePublisher(IImagePublisher):
    """A helper that takes images, publishes them using cameraio's virtual stream, and returns the stream URL to view
    the image."""

    cameraio: Final[ICameraIO]

    last_image: IImageBitmap | SupportsToImage | None = field(init=False, default=None)

    _log: logging.Logger = field(
        init=False, repr=False, default_factory=lambda: logging.prefix("dogfood.image_publisher")
    )

    @override
    def get_image_url(self, image):
        if image != self.last_image:
            return None
        return self.cameraio.get_vision_snapshot_url()

    @override
    def publish_image(self, image):
        if image is None:
            return None

        last_image = self.last_image
        ss_url = self.cameraio.get_vision_snapshot_url()

        if image is last_image:
            self._log.debug("skipping duplicate image", image=image)
            return ss_url

        last_image = image

        match image:
            case IImageBitmap():
                pass
            case SupportsToImage():
                image = image.to_image()

        self.cameraio.set_vision_snapshot(image)

        self._log.info(f"published image {image!r} to cameraio at {ss_url}")

        return ss_url
