# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Low-level code for wrangling OpenCV images, or `mat`s in OpenCV parlance."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal, Self, cast, override

import cv2
import numpy as np
from cv2.typing import MatLike

from glimmer.common import canvas2d
from glimmer.common.canvas2d.internals import (
    BaseImageBitmap,
    default_image_quality_for_mime_type,
    ensure_image_mime_type,
    image_mime_type_from_path,
)

type Colorspace = Literal["BGR", "BGRA", "RGB", "RGBA", "GRAY"]


class OpenCVBitmapImage(BaseImageBitmap):
    mat: MatLike
    colorspace: Colorspace

    def __init__(
        self,
        *,
        mat: MatLike,
        colorspace: Colorspace,
    ):
        height, width = mat.shape[:2]
        super().__init__(width=width, height=height)

        self.mat = mat
        self.colorspace = colorspace

    @override
    def __copy__(self) -> Self:
        # NOTE: Does not include timeline
        return self.__class__(
            mat=self.mat.copy(),
            colorspace=self.colorspace,
        )

    @override
    def __image_data__(self) -> canvas2d.ImageData:
        mat, _ = mat_convert_colorspace(
            self.mat,
            self.colorspace,
            "RGBA",
        )
        return cast(canvas2d.ImageData, mat)

    @override
    def save(self, filename: canvas2d.FSPathLike, quality: float | None = None):
        return mat_save_from_colorspace(
            filename=filename,
            mat=self.mat,
            colorspace=self.colorspace,
            quality=quality,
        )

    @override
    def encode(self, mime_type: canvas2d.ImageMIMETypeOrAlias = "image/png", quality: float | None = None) -> bytes:
        return mat_encode_from_colorspace(
            self.mat,
            colorspace=self.colorspace,
            mime_type=mime_type,
            quality=quality,
        )

    def to_colorspace(self, dst: Colorspace):
        self.mat, self.colorspace = mat_convert_colorspace(self.mat, self.colorspace, dst)
        return self

    def to_grayscale(self):
        return self.to_colorspace("GRAY")

    def to_bgr(self):
        return self.to_colorspace("BGR")

    def to_rgb(self):
        return self.to_colorspace("RGB")

    def to_rgba(self):
        return self.to_colorspace("RGBA")


def mat_guess_colorspace(mat: MatLike) -> Colorspace:
    channels = mat.shape[-1]
    match channels:
        case 1:
            return "GRAY"
        case 3:
            return "BGR"
        case 4:
            return "RGBA"
        case _:
            msg = "couldn't determine colorspace automatically, expect 1, 3, or 4 channels."
            raise ValueError(msg)


def mat_convert_colorspace(mat: MatLike, src: Colorspace, dst: Colorspace) -> tuple[MatLike, Colorspace]:
    if src == dst:
        return mat, dst

    code = cv2.__dict__.get(f"COLOR_{src}2{dst}")

    if code is None:
        msg = f"Can not convert from {src} to {dst}"
        raise ValueError(msg)

    mat = cv2.cvtColor(src=mat, code=code)
    return mat, dst


def mat_ensure_encodable_channel_order(mat: MatLike, colorspace: Colorspace) -> MatLike:
    """OpenCV's encoding requires images to be in either BGR(A), grayscale, or binary format, so if you pass RGBA data
    it'll save it with channels swapped. This method makes sure that the channel order is correct for encoding."""
    match colorspace:
        case "RGB":
            dst_colorspace = "BGR"
        case "RGBA":
            dst_colorspace = "BGRA"
        case _:
            dst_colorspace = colorspace

    mat, _ = mat_convert_colorspace(mat, colorspace, dst_colorspace)
    return mat


def mat_encode(mat: MatLike, *, mime_type: canvas2d.ImageMIMETypeOrAlias, quality: float | None = None) -> bytes:
    if quality is None:
        quality = default_image_quality_for_mime_type(mime_type)

    quality = min(int(quality * 100), 100)

    match ensure_image_mime_type(mime_type):
        case "image/jpeg":
            ext = ".jpg"
            flags = [cv2.IMWRITE_JPEG_QUALITY, quality]
        case "image/png":
            ext = ".png"
            flags = []
        case "image/webp":
            ext = ".webp"
            flags = [cv2.IMWRITE_WEBP_QUALITY, quality]

    _, result = cv2.imencode(ext, mat, flags)

    return result.tobytes()


def mat_encode_from_colorspace(
    mat: MatLike, *, colorspace: Colorspace, mime_type: canvas2d.ImageMIMETypeOrAlias, quality: float | None = None
) -> bytes:
    mat = mat_ensure_encodable_channel_order(mat, colorspace)
    return mat_encode(mat, mime_type=mime_type, quality=quality)


def mat_save(*, filename: canvas2d.FSPathLike, mat: MatLike, quality: float | None = None):
    img_format = image_mime_type_from_path(filename)
    encoded = mat_encode(mat, mime_type=img_format, quality=quality)
    Path(filename).write_bytes(encoded)


def mat_save_from_colorspace(
    *, filename: canvas2d.FSPathLike, mat: MatLike, colorspace: Colorspace, quality: float | None = None
):
    mat = mat_ensure_encodable_channel_order(mat, colorspace)
    return mat_save(filename=filename, mat=mat, quality=quality)


def mat_load(filename_or_bytes: canvas2d.FSPathLike | bytes) -> tuple[MatLike, Colorspace]:
    flags = cv2.IMREAD_UNCHANGED
    if isinstance(filename_or_bytes, str | Path | os.PathLike):
        mat: MatLike | None = cv2.imread(os.fspath(filename_or_bytes), flags)
        if mat is None:  # pyright: ignore[reportUnnecessaryComparison] - types for cv2.imread are incorrect, as it returns `None` if it fails to load the image.
            msg = f"could not load image from {filename_or_bytes}, does it exist?"
            raise OSError(msg)

    else:
        buf = np.frombuffer(filename_or_bytes, np.uint8)
        mat: MatLike | None = cv2.imdecode(buf, flags)

        if mat is None:  # pyright: ignore[reportUnnecessaryComparison] - types for cv2.imread are incorrect, as it returns `None` if it fails to load the image.
            msg = "could not load image from bytes"
            raise OSError(msg)

    # OpenCV will load images with an alpha channel as BGRA when using cv2.IMREAD_UNCHANGED.
    colorspace = "BGRA" if mat.shape[-1] == 4 else "BGR"

    return mat, colorspace
