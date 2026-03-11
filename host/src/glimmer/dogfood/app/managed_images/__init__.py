# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from .file_storage import FileStorage
from .ref import Image, ImageLike, ImageOrRef, ImageRef
from .store import IStore, SupportsReadImage, SupportsSaveImage, SupportsSaveImageStub
from .web import Handlers

__all__ = [
    "FileStorage",
    "Handlers",
    "IStore",
    "Image",
    "ImageLike",
    "ImageOrRef",
    "ImageRef",
    "SupportsReadImage",
    "SupportsSaveImage",
    "SupportsSaveImageStub",
]
