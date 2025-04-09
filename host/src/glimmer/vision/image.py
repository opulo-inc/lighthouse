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

import os
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Self, cast, override

import numpy as np
from cv2.typing import MatLike

from glimmer.common import canvas2d
from glimmer.common.canvas2d.internals import BaseImageBitmap, create_blank_image_data
from glimmer.common.canvas2d.ipython import display_image_from_data_url
from glimmer.common.geometry import BBox2D, CameraPose
from glimmer.common.paths import sanitize_path_name

from . import _opencv_image
from .image_grid_chart import ImageGridChart

type Colorspace = _opencv_image.Colorspace


class _BaseVisionImage(BaseImageBitmap):
    mat: MatLike
    colorspace: Colorspace
    camera_pose: CameraPose

    def __init__(
        self,
        *,
        mat: MatLike,
        colorspace: Colorspace,
        camera_pose: CameraPose | None = None,
    ):
        height, width = mat.shape[:2]

        super().__init__(width=width, height=height)

        self.mat = mat
        self.colorspace = colorspace

        if camera_pose is None:
            camera_pose = CameraPose.create_passthrough(image_size=(self.width, self.height))

        self.camera_pose = camera_pose

    @override
    def __image_data__(self) -> canvas2d.ImageData:
        mat, _ = _opencv_image.mat_convert_colorspace(
            self.mat,
            self.colorspace,
            "RGBA",
        )
        return cast(canvas2d.ImageData, mat)

    @override
    def save(self, filename: canvas2d.FSPathLike, quality: float | None = None):
        return _opencv_image.mat_save_from_colorspace(
            filename=filename,
            mat=self.mat,
            colorspace=self.colorspace,
            quality=quality,
        )

    @override
    def encode(self, mime_type: canvas2d.ImageMIMETypeOrAlias = "image/png", quality: float | None = None) -> bytes:
        return _opencv_image.mat_encode_from_colorspace(
            self.mat,
            colorspace=self.colorspace,
            mime_type=mime_type,
            quality=quality,
        )


class VisionImage(_BaseVisionImage, canvas2d.IImageBitmapCreator):
    name: str
    mat: MatLike
    colorspace: Colorspace
    pose: CameraPose
    _checkpoints: list[VisionImageCheckpoint]
    _annotations: list[VisionImageAnnotation]
    _timeline: list[VisionImageCheckpoint | VisionImageAnnotation]

    def __init__(
        self,
        src: MatLike | canvas2d.SupportsImageData | canvas2d.ImageData | canvas2d.SupportsToImage,
        *,
        name: str = "unnamed",
        colorspace: Colorspace | None = None,
        camera_pose: CameraPose | None = None,
    ):
        if isinstance(src, VisionImage):
            camera_pose = src.camera_pose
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

        super().__init__(mat=src, colorspace=colorspace, camera_pose=camera_pose)

        self.name = name

        # NOTE: Technically only the `_timeline` list is needed as it has all of the items in `_checkpoints` and
        # `_annotations` so you could just filter it to get those, but keeping a separate list has the benefit of
        # making the `annotations()`, `checkpoints()`, `last_checkpoint()`, etc functions a bit faster. The overhead
        # is pretty small, so it's not a big deal.
        self._timeline = []
        self._checkpoints = []
        self._annotations = []

    @override
    def __copy__(self) -> Self:
        # NOTE: Does not include checkpoints/annotations
        return self.__class__(
            self.mat.copy(),
            colorspace=self.colorspace,
            camera_pose=self.camera_pose,
            name=self.name,
        )

    @override
    @classmethod
    def create(
        cls,
        width: int,
        height: int,
        fill: canvas2d.Color = (0, 0, 0, 1),
        *,
        name: str = "unnamed",
        camera_pose: CameraPose | None = None,
    ) -> Self:
        data = create_blank_image_data(width, height, fill)
        return cls(data, name=name, camera_pose=camera_pose)

    @classmethod
    def create_empty(cls, name: str = "unnamed", camera_pose: CameraPose | None = None) -> Self:
        # Okay, not technically empty but empty enough.
        return cls(create_blank_image_data(1, 1), camera_pose=camera_pose, name=name)

    @override
    @classmethod
    def load(
        cls,
        filename_or_bytes: canvas2d.FSPathLike | bytes,
        *,
        camera_pose: CameraPose | None = None,
    ) -> Self:
        if isinstance(filename_or_bytes, os.PathLike | str):
            name = Path(filename_or_bytes).name
        else:
            name = "unnamed"

        mat, colorspace = _opencv_image.mat_load(filename_or_bytes)
        return cls(mat, colorspace=colorspace, name=name, camera_pose=camera_pose)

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

    def crop_corners(self, x0: int, y0: int, x1: int, y1: int) -> Self:
        h, w = self.mat.shape[:2]

        x0 = np.clip(x0, 0, w)
        y0 = np.clip(y0, 0, h)
        x1 = np.clip(x1, 0, w)
        y1 = np.clip(y1, 0, h)

        # Shortcut: if the crop results in the exact same dimensions, there's no need to do anything else.
        if x0 == 0 and y0 == 0 and x1 == w and y1 == w:
            return self

        self.mat = np.ascontiguousarray(self.mat[y0:y1, x0:x1])
        self.height, self.width = self.mat.shape[:2]
        self.camera_pose = self.camera_pose.crop_corners(x0, y0, x1, y1)
        return self

    def crop_xywh(self, x: int, y: int, w: int, h: int) -> Self:
        return self.crop_corners(x, y, x + w, y + h)

    def crop_bbox(self, bb: BBox2D):
        return self.crop_corners(int(bb.x1), int(bb.y1), int(bb.x2), int(bb.y2))

    def crop_centered(self, w: int, h: int):
        x = int((self.width / 2) - (w / 2))
        y = int((self.height / 2) - (h / 2))
        return self.crop_xywh(x, y, w, h)

    @property
    def checkpoints(self) -> Sequence[VisionImageCheckpoint]:
        return self._checkpoints

    @property
    def first_checkpoint(self) -> VisionImageCheckpoint | VisionImage:
        return self._checkpoints[0] if self.checkpoints else self

    @property
    def last_checkpoint(self) -> VisionImageCheckpoint | VisionImage:
        return self._checkpoints[-1] if self.checkpoints else self

    @property
    def annotations(self) -> Sequence[VisionImageAnnotation]:
        return self._annotations

    @property
    def last_annotation(self) -> VisionImageAnnotation | None:
        if not self.annotations:
            return None
        return self._annotations[-1]

    @property
    def timeline(self) -> Sequence[VisionImageAnnotation | VisionImageCheckpoint]:
        return self._timeline

    def add_checkpoint(self, label: str | None = None) -> VisionImageCheckpoint:
        if label is None:
            label = f"{len(self._timeline)}"

        checkpoint = VisionImageCheckpoint(
            mat=self.mat.copy(),
            colorspace=self.colorspace,
            camera_pose=self.camera_pose,
            num=len(self._timeline),
            label=label,
        )

        self._checkpoints.append(checkpoint)
        self._timeline.append(checkpoint)

        return checkpoint

    def add_annotation(
        self, annotated: canvas2d.IImageBitmap | canvas2d.SupportsToImage, label: str | None = None
    ) -> VisionImageAnnotation:
        if not isinstance(annotated, canvas2d.SupportsImageEncoding):
            annotated = canvas2d.ImageBitmap(annotated)

        entry = VisionImageAnnotation(
            num=len(self._timeline),
            image=annotated,
            label=label,
            width=annotated.width,
            height=annotated.height,
        )
        self._annotations.append(entry)
        self._timeline.append(entry)

        return entry

    def restore_checkpoint(self, checkpoint: VisionImageCheckpoint):
        self.mat = checkpoint.mat.copy()
        self.colorspace = checkpoint.colorspace

    def save_checkpoints(self, filename: canvas2d.FSPathLike):
        """Saves each annotation in the timeline as a separate image."""
        for checkpoint in self.checkpoints:
            checkpoint.save(filename, with_label=True)

    def save_annotations(self, filename: canvas2d.FSPathLike):
        """Saves each annotation in the timeline as a separate image."""
        for annotation in self.annotations:
            annotation.save(filename, with_label=True)

    def save_timeline_items(self, filename: canvas2d.FSPathLike):
        """Saves each item in the timeline as a separate image."""
        self.save(filename)
        self.save_checkpoints(filename)
        self.save_annotations(filename)

    def save_timeline(self, filename: canvas2d.FSPathLike) -> canvas2d.SupportsImageData:
        """Saves the entire timeline as a single image chart."""
        chart = self.create_timeline_chart()
        chart.save(filename)
        return chart.canvas

    def create_timeline_chart(self) -> ImageGridChart:
        images = [*self._timeline, self]
        image_sizes = np.array([[item.width, item.height] for item in images], dtype=int)
        max_width, max_height = np.max(image_sizes, axis=0)

        row_labels = [
            *(f"{image.num}" if isinstance(image, VisionImageCheckpoint) else "" for image in self._timeline),
            "-",
        ]
        cell_labels = [*(image.label for image in self._timeline), "final image"]

        chart = ImageGridChart(
            rows=len(images),
            row_labels=row_labels,
            columns=1,
            column_labels=[f"{self.name} timeline"],
            cell_size=(max_width, max_height),
            cell_have_labels=True,
            border_size=2,
        )

        for row, (image, label) in enumerate(zip(images, cell_labels, strict=True)):
            match image:
                case VisionImageCheckpoint():
                    color = "#a3ffcf"
                case VisionImageAnnotation():
                    color = "#c5a3ff"
                case _:
                    color = "#fff"

            chart.draw_cell(0, row, image=image, label=label, border_color=color)

        chart.draw()
        return chart


class VisionImageCheckpoint(_BaseVisionImage):
    label: str | None
    num: int

    def __init__(
        self,
        *,
        mat: MatLike,
        colorspace: Colorspace,
        camera_pose: CameraPose,
        num: int,
        label: str | None,
    ):
        super().__init__(mat=mat, colorspace=colorspace, camera_pose=camera_pose)
        self.num = num
        self.label = label

    @override
    def save(self, filename: canvas2d.FSPathLike, quality: float | None = None, *, with_label: bool = False):
        filename = Path(filename)
        if with_label:
            label = self.label if self.label is not None else ""
            filename = sanitize_path_name(filename.with_stem(f"{filename.stem}-{self.num:02d}-{label}"))
        super().save(filename=filename, quality=quality)

    @override
    def __copy__(self) -> Self:
        return self.__class__(
            mat=self.mat.copy(),
            colorspace=self.colorspace,
            camera_pose=self.camera_pose,
            num=self.num,
            label=self.label,
        )

    def _repr_html_(self):
        return display_image_from_data_url(self.to_data_url(), f"{self.num} - {self.label}")


@dataclass(frozen=True, slots=True, kw_only=True)
class VisionImageAnnotation(BaseImageBitmap):
    num: int
    label: str | None
    image: canvas2d.IImageBitmap
    width: int
    height: int

    @override
    def __copy__(self) -> Self:
        return self.__class__(
            num=self.num,
            label=self.label,
            image=self.image,
            width=self.width,
            height=self.height,
        )

    @override
    def save(self, filename: canvas2d.FSPathLike, quality: float | None = None, *, with_label: bool = False):
        filename = Path(filename)
        if with_label:
            label = self.label if self.label is not None else ""
            filename = sanitize_path_name(filename.with_stem(f"{filename.stem}-{self.num:02d}-{label}"))
        self.image.save(filename, quality=quality)

    @override
    def __image_data__(self) -> canvas2d.ImageData:
        return self.image.__image_data__()

    @override
    def encode(self, mime_type: canvas2d.ImageMIMETypeOrAlias = "image/png", quality: float | None = None) -> bytes:
        return self.image.encode(mime_type=mime_type, quality=quality)

    def _repr_html_(self):
        return display_image_from_data_url(self.to_data_url(), f"{self.num} - {self.label}")
