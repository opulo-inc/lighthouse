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

    @property
    def url(self) -> str:
        """Returns the URL path to access this image from a web server, if `Handlers` is wired up."""
        return f"/managed-images/{self.ulid!s}"


type Image = canvas2d.IImageBitmap
type ImageLike = canvas2d.ImageLike
type ImageOrRef = ImageRef | ImageLike
