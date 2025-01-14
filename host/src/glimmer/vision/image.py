# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""An implementation of ImageBitmap backed by OpenCV."""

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
    create_blank_image_data,
    default_image_quality_for_mime_type,
    ensure_image_mime_type,
    image_mime_type_from_path,
)
from glimmer.common.canvas2d.ipython import display_figure, display_image_from_data_url, display_image_grid
from glimmer.common.canvas2d.types import PathLike
from glimmer.common.paths import sanitize_path_name

type Colorspace = Literal["BGR", "BGRA", "RGB", "RGBA", "GRAY"]


class _BaseVisionImage(BaseImageBitmap):
    mat: MatLike
    colorspace: Colorspace

    def __init__(self, mat: MatLike, colorspace: Colorspace):
        height, width = mat.shape[:2]

        super().__init__(width=width, height=height)
        self.mat = mat
        self.colorspace = colorspace

    @override
    def __image_data__(self) -> canvas2d.ImageData:
        mat, _ = _mat_convert_colorspace(self.mat, self.colorspace, "RGBA")
        return cast(canvas2d.ImageData, mat)

    @override
    def save(self, filename: PathLike, quality: float | None = None):
        mat = _mat_ensure_encodable_channel_order(self.mat, self.colorspace)
        return _mat_save(filename=filename, mat=mat, quality=quality)

    @override
    def encode(self, mime_type: canvas2d.ImageMIMETypeOrAlias = "image/png", quality: float | None = None) -> bytes:
        mat = _mat_ensure_encodable_channel_order(self.mat, self.colorspace)
        return _mat_encode(mat, mime_type=mime_type, quality=quality)

    @override
    def __copy__(self) -> Self:
        return self.__class__(self.mat.copy(), colorspace=self.colorspace)


class VisionImage(_BaseVisionImage, canvas2d.IImageBitmapCreator):
    mat: MatLike
    colorspace: Colorspace
    checkpoints: list[VisionImageCheckpoint]

    def __init__(
        self,
        src: MatLike | canvas2d.SupportsImageData | canvas2d.ImageData | canvas2d.SupportsToImage,
        colorspace: Colorspace | None = None,
    ):
        if isinstance(src, VisionImage):
            colorspace = src.colorspace
            src = src.mat

        elif isinstance(src, canvas2d.SupportsImageData):
            colorspace = "RGBA"
            src = src.__image_data__()

        elif isinstance(src, canvas2d.SupportsToImage):
            colorspace = "RGBA"
            src = src.to_image().__image_data__()

        elif src.shape[-1] == 4:
            if colorspace is None:
                colorspace = "RGBA"

        if colorspace is None:
            colorspace = _mat_guess_colorspace(src)

        super().__init__(mat=src, colorspace=colorspace)

        self.colorspace = colorspace

        self.checkpoints = _CheckpointList()

    @override
    @classmethod
    def create(cls, width: int, height: int, fill: canvas2d.Color = (0, 0, 0, 1)) -> Self:
        data = create_blank_image_data(width, height, fill)
        return cls(data)

    @override
    @classmethod
    def load(cls, filename_or_bytes: PathLike | bytes) -> Self:
        return cls(*_mat_load(filename_or_bytes))

    def to_colorspace(self, dst: Colorspace):
        self.mat, self.colorspace = _mat_convert_colorspace(self.mat, self.colorspace, dst)
        return self

    def to_grayscale(self):
        return self.to_colorspace("GRAY")

    def to_bgr(self):
        return self.to_colorspace("BGR")

    def to_rgb(self):
        return self.to_colorspace("RGB")

    def to_rgba(self):
        return self.to_colorspace("RGBA")

    def checkpoint(
        self, label: str | None = None, annotated: canvas2d.SupportsImageData | None = None
    ) -> VisionImageCheckpoint:
        if label is None:
            label = f"{len(self.checkpoints)}"

        if annotated is not None:
            annotated = canvas2d.ImageBitmap(annotated)

        checkpoint = VisionImageCheckpoint(
            mat=self.mat.copy(),
            colorspace=self.colorspace,
            label=label,
            annotated=annotated,
        )

        self.checkpoints.append(checkpoint)

        return checkpoint

    def restore_checkpoint(self, checkpoint: VisionImageCheckpoint):
        self.mat = checkpoint.mat.copy()
        self.colorspace = checkpoint.colorspace

    def save_checkpoints(self, filename: str | Path):
        filename = Path(filename)

        for n, checkpoint in enumerate(self.checkpoints):
            checkpoint_filename = sanitize_path_name(filename.with_stem(f"{filename.stem}-{n}-{checkpoint.label}"))
            checkpoint.save(checkpoint_filename)

    def clear_checkpoints(self):
        self.checkpoints = _CheckpointList()


class VisionImageCheckpoint(_BaseVisionImage):
    label: str
    mat: MatLike
    colorspace: Colorspace
    annotated: canvas2d.IImageBitmap | None

    def __init__(
        self, mat: MatLike, colorspace: Colorspace, label: str, annotated: canvas2d.IImageBitmap | None = None
    ):
        super().__init__(mat=mat, colorspace=colorspace)
        self.label = label
        self.annotated = annotated

    @override
    def save(self, filename: PathLike, quality: float | None = None, *, include_annotated: bool = True):
        filename = Path(filename)

        super().save(filename=filename, quality=quality)

        if include_annotated and self.annotated is not None:
            annotated_filename = filename.with_suffix(f".annotated{filename.suffix}")
            self.annotated.save(annotated_filename)

    def _repr_html_(self):
        if self.annotated is None:
            return display_image_from_data_url(self.to_data_url(), self.label)

        return display_figure(
            contents=f"""
                <div onclick="javascript: this.querySelectorAll('img').forEach((e) => e.style.display = e.style.display == 'block' ? 'none' : 'block')">
                  <img style="display: none;" src="{self.to_data_url()}">
                  <img style="display: block; outline-offset: -1px; outline: 1px solid cyan;" src="{self.annotated.to_data_url()}">
                </div>
            """,
            caption=f"""{self.label} <span style="color: cyan;" title="annotated">*</span>""",
        )


class _CheckpointList(list):
    """Custom list subclass for checkpoints that shows a nicely-formatted list in IPython"""

    slots = ()

    def _repr_html_(self):
        return display_image_grid(self)


def _mat_guess_colorspace(mat: MatLike) -> Colorspace:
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


def _mat_convert_colorspace(mat: MatLike, src: Colorspace, dst: Colorspace) -> tuple[MatLike, Colorspace]:
    if src == dst:
        return mat, dst

    code = cv2.__dict__.get(f"COLOR_{src}2{dst}")

    if not code:
        msg = f"Can not convert from {src} to {dst}"
        raise ValueError(msg)

    mat = cv2.cvtColor(src=mat, code=code)
    return mat, dst


def _mat_ensure_encodable_channel_order(mat: MatLike, colorspace: Colorspace) -> MatLike:
    """OpenCV's encoding requires images to be in either BGR(A), grayscle, or binary format, so if you pass RGBA data
    it'll save it with channels swapped. This method makes sure that the channel order is correct for encoding."""
    match colorspace:
        case "RGB":
            dst_colorspace = "BGR"
        case "RGBA":
            dst_colorspace = "BGRA"
        case _:
            dst_colorspace = colorspace

    mat, _ = _mat_convert_colorspace(mat, colorspace, dst_colorspace)
    return mat


def _mat_encode(mat: MatLike, mime_type: canvas2d.ImageMIMETypeOrAlias, quality: float | None = None) -> bytes:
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


def _mat_load(filename_or_bytes: PathLike | bytes) -> tuple[MatLike, Colorspace]:
    flags = cv2.IMREAD_UNCHANGED
    if isinstance(filename_or_bytes, str | Path | os.PathLike):
        mat = cv2.imread(os.fspath(filename_or_bytes), flags)
    else:
        buf = np.frombuffer(filename_or_bytes, np.uint8)
        mat = cv2.imdecode(buf, flags)

    # OpenCV will load images with an alpha channel as BGRA when using cv2.IMREAD_UNCHANGED.
    colorspace = "BGRA" if mat.shape[-1] == 4 else "BGR"

    return mat, colorspace


def _mat_save(filename: PathLike, mat: MatLike, quality: float | None = None):
    img_format = image_mime_type_from_path(filename)
    encoded = _mat_encode(mat, img_format, quality)
    Path(filename).write_bytes(encoded)
