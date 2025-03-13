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
from copy import copy
from dataclasses import dataclass
from pathlib import Path
from typing import Self, cast, override

import cv2
import numpy as np
from cv2.typing import MatLike

from glimmer.common import canvas2d
from glimmer.common.canvas2d.internals import BaseImageBitmap, create_blank_image_data
from glimmer.common.canvas2d.ipython import display_image_from_data_url
from glimmer.common.math.bbox2d import BBox2D
from glimmer.common.paths import sanitize_path_name

from . import _opencv_image
from .camera_pose import CameraPose
from .image_grid_chart import ImageGridChart

type Colorspace = _opencv_image.Colorspace


class _BaseVisionImage(BaseImageBitmap):
    mat: MatLike
    mask: VisionImageMask | None
    colorspace: Colorspace
    camera_pose: CameraPose

    def __init__(
        self,
        *,
        mat: MatLike,
        colorspace: Colorspace,
        camera_pose: CameraPose | None = None,
        mask: VisionImageMask | None = None,
    ):
        height, width = mat.shape[:2]

        super().__init__(width=width, height=height)

        self.mat = mat
        self.colorspace = colorspace
        self.mask = mask

        if camera_pose is None:
            camera_pose = CameraPose.create_passthrough(image_size=(self.width, self.height))

        self.camera_pose = camera_pose

    def masked_mat(self) -> MatLike:
        if self.mask is None:
            return self.mat
        return self.mask.apply(self.mat.copy())

    @override
    def __image_data__(self) -> canvas2d.ImageData:
        mat, _ = _opencv_image.mat_convert_colorspace(
            self.masked_mat(),
            self.colorspace,
            "RGBA",
        )
        return cast(canvas2d.ImageData, mat)

    @override
    def save(self, filename: canvas2d.FSPathLike, quality: float | None = None):
        return _opencv_image.mat_save_from_colorspace(
            filename=filename,
            mat=self.masked_mat(),
            colorspace=self.colorspace,
            quality=quality,
        )

    @override
    def encode(self, mime_type: canvas2d.ImageMIMETypeOrAlias = "image/png", quality: float | None = None) -> bytes:
        return _opencv_image.mat_encode_from_colorspace(
            self.masked_mat(),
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
        mask: VisionImageMask | None = None,
    ):
        if isinstance(src, VisionImage):
            camera_pose = src.camera_pose
            colorspace = src.colorspace
            mask = copy(src.mask)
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

        super().__init__(mat=src, colorspace=colorspace, camera_pose=camera_pose, mask=mask)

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
            mask=copy(self.mask),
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
        mask: VisionImageMask | None = None,
    ) -> Self:
        data = create_blank_image_data(width, height, fill)
        return cls(data, mask=mask, name=name, camera_pose=camera_pose)

    @override
    @classmethod
    def load(
        cls,
        filename_or_bytes: canvas2d.FSPathLike | bytes,
        *,
        mask: VisionImageMask | None = None,
        camera_pose: CameraPose | None = None,
    ) -> Self:
        if isinstance(filename_or_bytes, os.PathLike | str):
            name = Path(filename_or_bytes).name
        else:
            name = "unnamed"

        mat, colorspace = _opencv_image.mat_load(filename_or_bytes)
        return cls(mat, colorspace=colorspace, mask=mask, name=name, camera_pose=camera_pose)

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
        self.camera_pose = self.camera_pose.cropped_corners(x0, y0, x1, y1)
        return self

    def crop_xywh(self, x: int, y: int, w: int, h: int) -> Self:
        return self.crop_corners(x, y, x + w, y + h)

    def crop_bbox(self, bb: BBox2D):
        return self.crop_corners(int(bb.x1), int(bb.y1), int(bb.x2), int(bb.y2))

    def crop_centered(self, w: int, h: int):
        x = int((self.width / 2) - (w / 2))
        y = int((self.height / 2) - (h / 2))
        return self.crop_xywh(x, y, w, h)

    def create_mask(self) -> VisionImageMask:
        """Creates or gets the current mask for this image.

        Masks can be used to filter the image to focus on specific areas. Note that very few vision functions are
        mask-aware, you'll typically need to use `bake_mask()`. Note that `filters.histogram()` is **specifically**
        mask-aware, allowing you to more easily get the histogram of a specific region of the image.
        """
        if self.mask is None:
            self.mask = VisionImageMask.create(self.width, self.height, 0)
        return self.mask

    def bake_mask(self):
        """Bake the current mask into the image.

        This sets all masked pixels to zero (black). Note that this can cause issues for some operations, since it
        will typically replace pixels with black which could lead to things like false edges.
        """
        self.mat = self.masked_mat()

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
            mask=copy(self.mask),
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
        self.mask = copy(checkpoint.mask)

    def save_checkpoints(self, filename: canvas2d.FSPathLike):
        """Saves each annotation in the timeline as a separate image."""
        for checkpoint in self.checkpoints:
            checkpoint.save(filename)

    def save_annotations(self, filename: canvas2d.FSPathLike):
        """Saves each annotation in the timeline as a separate image."""
        for annotation in self.annotations:
            annotation.save(filename)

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


class VisionImageMask:
    mat: MatLike

    def __init__(self, mat: MatLike):
        super().__init__()
        self.mat = mat

    @classmethod
    def create(cls, width: int, height: int, fill: int = 0):
        mat = np.full(
            shape=(height, width),
            fill_value=_mask_v(fill),
            dtype=np.uint8,
        )
        return cls(mat)

    def __copy__(self) -> Self:
        return self.__class__(self.mat.copy())

    def apply(self, mat: MatLike) -> MatLike:
        if len(mat.shape) == 3:
            zero = np.zeros_like(mat[-1], shape=mat.shape[-1])
        else:
            zero = 0

        mat[self.mat < 1] = zero
        return mat

    def _fill(self, fill):
        return

    def fill(self, fill: int = 0):
        self.mat[:] = _mask_v(fill)

    def circle(self, x: int, y: int, radius: int, fill: int = 1):
        cv2.circle(
            self.mat,
            (x, y),
            radius,
            [_mask_v(fill)],
            cv2.FILLED,
        )

    def rect(self, x: int, y: int, width: int, height: int, fill: int = 1):
        cv2.rectangle(
            self.mat,
            rec=(x, y, width, height),
            color=[_mask_v(fill)],
            thickness=cv2.FILLED,
        )

    def inset_rect(self, x: int, y: int, fill: int = 1):
        h, w = self.mat.shape[:2]
        new_w = w - (x * 2)
        new_h = h - (y * 2)
        self.rect(x, y, new_w, new_h, fill)

    def inset_circle(self, r: int, fill: int = 1):
        h, w = self.mat.shape[:2]
        cx, cy = w / 2, h / 2
        self.circle(int(cx), int(cy), r, fill=fill)


def _mask_v(v: int | bool):
    return 255 if v else 0


class VisionImageCheckpoint(_BaseVisionImage):
    label: str | None
    num: int

    def __init__(
        self,
        *,
        mat: MatLike,
        colorspace: Colorspace,
        camera_pose: CameraPose,
        mask: VisionImageMask | None,
        num: int,
        label: str | None,
    ):
        super().__init__(mat=mat, colorspace=colorspace, camera_pose=camera_pose, mask=mask)
        self.num = num
        self.label = label

    @override
    def save(self, filename: canvas2d.FSPathLike, quality: float | None = None):
        filename = Path(filename)
        label = self.label if self.label is not None else ""
        filename = sanitize_path_name(filename.with_stem(f"{filename.stem}-{self.num:02d}-{label}"))
        super().save(filename=filename, quality=quality)

    @override
    def __copy__(self) -> Self:
        return self.__class__(
            mat=self.mat.copy(),
            colorspace=self.colorspace,
            camera_pose=self.camera_pose,
            mask=copy(self.mask),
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
    def save(self, filename: canvas2d.FSPathLike, quality: float | None = None):
        filename = Path(filename)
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
