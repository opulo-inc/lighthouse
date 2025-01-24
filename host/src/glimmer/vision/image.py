# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Image container for computer vision tasks.

`VisionImage` is a wrapper over the lower-level representation of images used by various computer vision algorithms.
It extends the usual `ImageBitmap` interface with colorspaces and checkpointing (history tracking).

Currently this is backed by OpenCV, but is designed not to be explicitly dependent on it so that we could utilize other
libraries like scikit-image if needed.
"""

from __future__ import annotations

from pathlib import Path
from typing import Self, cast, override

from cv2.typing import MatLike

from glimmer.common import canvas2d
from glimmer.common.canvas2d.internals import BaseImageBitmap, create_blank_image_data
from glimmer.common.canvas2d.ipython import display_figure, display_image_from_data_url, display_image_grid
from glimmer.common.canvas2d.types import PathLike
from glimmer.common.paths import sanitize_path_name

from . import _opencv_image

type Colorspace = _opencv_image.Colorspace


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
        mat, _ = _opencv_image.mat_convert_colorspace(self.mat, self.colorspace, "RGBA")
        return cast(canvas2d.ImageData, mat)

    @override
    def save(self, filename: PathLike, quality: float | None = None):
        mat = _opencv_image.mat_ensure_encodable_channel_order(self.mat, self.colorspace)
        return _opencv_image.mat_save(filename=filename, mat=mat, quality=quality)

    @override
    def encode(self, mime_type: canvas2d.ImageMIMETypeOrAlias = "image/png", quality: float | None = None) -> bytes:
        mat = _opencv_image.mat_ensure_encodable_channel_order(self.mat, self.colorspace)
        return _opencv_image.mat_encode(mat, mime_type=mime_type, quality=quality)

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
            colorspace = _opencv_image.mat_guess_colorspace(src)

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
        return cls(*_opencv_image.mat_load(filename_or_bytes))

    def to_colorspace(self, dst: Colorspace):
        self.mat, self.colorspace = _opencv_image.mat_convert_colorspace(self.mat, self.colorspace, dst)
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
