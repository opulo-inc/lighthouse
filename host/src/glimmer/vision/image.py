# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""An implementation of ImageBitmap backed by OpenCV."""

from __future__ import annotations

import os
from copy import copy
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Self, cast, override

import cv2
import numpy as np
from cv2.typing import MatLike

from glimmer.common import canvas2d
from glimmer.common.canvas2d.internals import (
    create_blank_image_data,
    default_encoded_image_quality,
    encoded_image_format_from_path,
)
from glimmer.common.paths import sanitize_path_name

type ColorSpace = Literal["BGR", "BGRA", "RGB", "RGBA", "GRAY"]


class VisionImage(canvas2d.IImageBitmap):
    mat: MatLike
    colorspace: ColorSpace
    checkpoints: list[VisionImageCheckpoint]

    def __init__(
        self,
        src: MatLike | canvas2d.IHasImageData | canvas2d.ImageData,
        colorspace: ColorSpace | None = None,
    ):
        super().__init__()

        if isinstance(src, VisionImage):
            colorspace = src.colorspace
            src = src.mat

        elif isinstance(src, canvas2d.IHasImageData):
            colorspace = "RGBA"
            src = src.__image_data__()

        elif src.shape[-1] == 4:
            if colorspace is None:
                colorspace = "RGBA"

        self.mat = src
        self.height, self.width = src.shape[:2]

        if colorspace is None:
            colorspace = _mat_guess_colorspace(src)

        self.colorspace = colorspace

        self.checkpoints = []

    @override
    def data(self) -> canvas2d.ImageData:
        if self.colorspace == "RGBA":
            return cast(canvas2d.ImageData, self.mat)
        return copy(self).to_colorspace("RGBA").data()

    @override
    @classmethod
    def create(cls, width: int, height: int, fill: canvas2d.Color = (0, 0, 0, 1)) -> Self:
        data = create_blank_image_data(width, height, fill)
        return cls(data)

    @override
    @classmethod
    def load(cls, filename_or_bytes: str | Path | bytes) -> Self:
        return cls(*_mat_load(filename_or_bytes))

    @override
    def save(self, filename: str | Path, quality: float | None = None):
        return _mat_save(filename=filename, mat=self.mat, quality=quality)

    @override
    def encode(self, format: canvas2d.EncodedImageFormat, quality: float | None = None) -> bytes:
        return _mat_encode(self.mat, format, quality)

    def to_colorspace(self, dst: ColorSpace):
        src = self.colorspace
        if src == dst:
            return self

        code = cv2.__dict__.get(f"COLOR_{src}2{dst}")

        if not code:
            msg = f"Can not convert from {src} to {dst}"
            raise ValueError(msg)

        self.mat = cv2.cvtColor(src=self.mat, code=code)
        self.colorspace = dst
        return self

    def to_grayscale(self):
        return self.to_colorspace("GRAY")

    def to_bgr(self):
        return self.to_colorspace("BGR")

    def to_rgb(self):
        return self.to_colorspace("RGB")

    def to_rgba(self):
        return self.to_colorspace("RGBA")

    def __copy__(self) -> Self:
        return self.__class__(self.mat.copy(), colorspace=self.colorspace)

    def checkpoint(self, label: str | None = None, annotated: canvas2d.IHasImageData | None = None):
        if label is None:
            label = f"{len(self.checkpoints)}"

        if annotated is not None:
            annotated = canvas2d.ImageBitmap(annotated)

        self.checkpoints.append(
            VisionImageCheckpoint(
                label=label,
                mat=self.mat.copy(),
                colorspace=self.colorspace,
                annotated=annotated,
            )
        )

    def restore_checkpoint(self, checkpoint: VisionImageCheckpoint):
        self.mat = checkpoint.mat.copy()
        self.colorspace = checkpoint.colorspace

    def save_checkpoints(self, filename: str | Path):
        filename = Path(filename)

        for n, checkpoint in enumerate(self.checkpoints):
            checkpoint_filename = sanitize_path_name(filename.with_stem(f"{filename.stem}-{n}-{checkpoint.label}"))
            checkpoint.save(checkpoint_filename)

    def clear_checkpoints(self):
        self.checkpoints = []


@dataclass
class VisionImageCheckpoint:
    label: str
    mat: MatLike
    colorspace: ColorSpace
    annotated: canvas2d.IImageBitmap | None = None

    def save(self, filename: str | Path, quality: float | None = None):
        filename = Path(filename)
        _mat_save(filename=filename, mat=self.mat, quality=quality)

        if self.annotated is not None:
            annotated_filename = filename.with_suffix(f".annotated{filename.suffix}")
            self.annotated.save(annotated_filename)


def _mat_guess_colorspace(mat: MatLike) -> ColorSpace:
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


def _mat_encode(mat: MatLike, format: canvas2d.EncodedImageFormat, quality: float | None = None) -> bytes:
    if quality is None:
        quality = default_encoded_image_quality(format)

    quality = min(int(quality * 100), 100)

    match format:
        case "jpg":
            flags = [cv2.IMWRITE_JPEG_QUALITY, quality]
        case "png":
            flags = []
        case "webp":
            flags = [cv2.IMWRITE_WEBP_QUALITY, quality]

    _, result = cv2.imencode(f".{format}", mat, flags)

    return result.tobytes()


def _mat_load(filename_or_bytes: str | Path | bytes) -> tuple[MatLike, ColorSpace]:
    flags = cv2.IMREAD_UNCHANGED
    if isinstance(filename_or_bytes, str | Path):
        mat = cv2.imread(os.fspath(filename_or_bytes), flags)
    else:
        buf = np.frombuffer(filename_or_bytes, np.uint8)
        mat = cv2.imdecode(buf, flags)

    # OpenCV will load images with an alpha channel as BGRA when using cv2.IMREAD_UNCHANGED.
    colorspace = "BGRA" if mat.shape[-1] == 4 else "BGR"

    return mat, colorspace


def _mat_save(filename: str | Path, mat: MatLike, quality: float | None = None):
    img_format = encoded_image_format_from_path(filename)
    encoded = _mat_encode(mat, img_format, quality)
    Path(filename).write_bytes(encoded)
