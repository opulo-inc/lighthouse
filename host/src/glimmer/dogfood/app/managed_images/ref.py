# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ulid import ULID

from glimmer.common import canvas2d


@dataclass(frozen=True, slots=True, kw_only=True)
class ImageRef:
    ulid: ULID

    path: Path
    """The path to the on-disk image

    NOTE: Do not use this path to load the image directly, as it will create a copy in memory. Instead, use
    `Manager.resolve()` to get the image in memory, which will handle loading and evicting as necessary.
    """

    base_url: str = "/managed_images"
    """The base URL path where managed images are served from."""

    @property
    def url(self) -> str:
        """Returns the relative URL to access this image from a web server, if `Handlers` is wired up."""
        return f"{self.base_url}/{self.ulid!s}"


type ImageOrRef = ImageRef | canvas2d.IImageBitmap | canvas2d.SupportsToImage
