# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import weakref
from collections.abc import Generator, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, overload, override

import numpy as np
from cv2.typing import MatLike
from ulid import ULID

from glimmer.common import canvas2d
from glimmer.common.canvas2d.internals import ImageEncodingWithToImageMixin
from glimmer.common.geometry import CameraPose

from . import _opencv_image
from .image_grid_chart import ImageGridChart
from .save_helpers import log_image_save, make_image_filename

type _TimelineItem = Checkpoint | Annotation
type _TimelineKey = str | int
type _AnnotationLike = canvas2d.IImageBitmap | canvas2d.SupportsToImage

if TYPE_CHECKING:
    from .image import VisionImage


class Timeline:
    """Timeline provides a history for `VisionImage`, extremely useful for keeping track of how an image goes through
    different stages of image processing and analysis."""

    _image: weakref.ReferenceType[VisionImage]
    _items: dict[_TimelineKey, _TimelineItem]

    def __init__(self, image: VisionImage):
        super().__init__()
        self._image = weakref.ref(image)
        self._items = {}

    def _image_or_raise(self) -> VisionImage:
        # NOTE: image a weakref to avoid GC reference cycles.
        image = self._image()
        if image is None:
            msg = "can not modify image timeline, the image is dead"
            raise RuntimeError(msg)
        return image

    @overload
    def add(
        self,
        *,
        annotation: None = None,
        key: _TimelineKey | None = None,
        label: str | None = None,
        overwrite: bool = False,
    ) -> Checkpoint: ...
    @overload
    def add(
        self,
        *,
        annotation: _AnnotationLike,
        key: _TimelineKey | None = None,
        label: str | None = None,
        overwrite: bool = False,
    ) -> Annotation: ...
    def add(
        self,
        *,
        annotation: _AnnotationLike | None = None,
        key: _TimelineKey | None = None,
        label: str | None = None,
        overwrite: bool = False,
    ) -> Checkpoint | Annotation:
        """Add a checkpoint or annotation."""
        if annotation is not None:
            return self.add_annotation(annotation, key=key, label=label, overwrite=overwrite)
        return self.add_checkpoint(key=key, label=label, overwrite=overwrite)

    #
    # Checkpoints
    #

    def add_checkpoint(
        self, *, key: _TimelineKey | None = None, label: str | None = None, overwrite: bool = False
    ) -> Checkpoint:
        if key is None:
            key = len(self)

        if not overwrite and key in self:
            checkpoint = self.get_checkpoint(key)
            assert checkpoint is not None
            return checkpoint

        image = self._image_or_raise()

        checkpoint = Checkpoint(
            num=len(self),
            key=key,
            label=label,
            width=image.width,
            height=image.height,
            mat=image.mat.copy(),
            colorspace=image.colorspace,
            camera_pose=image.camera_pose,
        )

        self._items[key] = checkpoint

        return checkpoint

    def get_checkpoint(self, key: _TimelineKey) -> Checkpoint | None:
        checkpoint = self._items.get(key)
        if not isinstance(checkpoint, Checkpoint):
            return None
        return checkpoint

    def checkpoints(self) -> Mapping[_TimelineKey, Checkpoint]:
        return {key: value for key, value in self._items.items() if isinstance(value, Checkpoint)}

    def restore(self, key_or_checkpoint: _TimelineKey | Checkpoint) -> None:
        checkpoint = key_or_checkpoint if isinstance(key_or_checkpoint, Checkpoint) else self[key_or_checkpoint]
        assert isinstance(checkpoint, Checkpoint)

        image = self._image_or_raise()

        image.mat = checkpoint.mat.copy()
        image.colorspace = checkpoint.colorspace

    def start(self) -> Checkpoint:
        """Gets the very first checkpoint, creating it if necessary."""
        if (checkpoint := self.get_checkpoint("start")) is not None:
            return checkpoint
        return self.add_checkpoint(key="start", label="start")

    def end(self) -> Checkpoint | VisionImage:
        """Returns the last checkpoint or the current image."""
        checkpoints = self.checkpoints()
        if not checkpoints:
            return self._image_or_raise()
        return list(checkpoints.values())[-1]

    #
    # Annotations
    #

    def add_annotation(
        self,
        annotation: _AnnotationLike,
        *,
        key: _TimelineKey | None = None,
        label: str | None = None,
        overwrite: bool = False,
    ) -> Annotation:
        if key is None:
            key = len(self)

        if not overwrite and key in self:
            entry = self.get_annotation(key)
            assert entry is not None
            return entry

        if not isinstance(annotation, canvas2d.SupportsImageEncoding):
            annotation = canvas2d.ImageBitmap(annotation)

        entry = Annotation(
            num=len(self),
            key=key,
            label=label,
            width=annotation.width,
            height=annotation.height,
            image=annotation,
        )

        self._items[key] = entry

        return entry

    def get_annotation(self, key) -> Annotation | None:
        annotation = self._items.get(key)
        if not isinstance(annotation, Annotation):
            return None
        return annotation

    def annotations(self) -> Mapping[_TimelineKey, Annotation]:
        return {key: value for key, value in self._items.items() if isinstance(value, Annotation)}

    def last_annotation(self) -> Annotation | None:
        annotations = self.annotations()
        if not annotations:
            return None
        return list(annotations.values())[-1]

    #
    # Saving / rendering
    #

    def save_items(self, filename: canvas2d.FSPathLike, *, unique: bool = True):
        """Saves each item in the timeline as a separate image."""
        # use the same ULID for all items so they're saved together.
        if unique is True:
            ulid = ULID()
        else:
            ulid = False

        for item in self:
            item.save(filename, unique=ulid)

    def save_chart(self, filename: canvas2d.FSPathLike, *, unique: bool = True) -> canvas2d.SupportsImageData:
        """Saves the entire timeline as a single image chart."""
        chart = self.create_chart()
        chart.save(filename, unique=unique)
        return chart

    def create_chart(self) -> ImageGridChart:
        images = list(self)
        image_sizes = np.array([[item.width, item.height] for item in images], dtype=int)
        max_width, max_height = np.max(image_sizes, axis=0)

        row_labels = [f"{image.num}" for image in images]
        cell_labels = [image.label for image in images]

        image = self._image()
        image_name = image.name if image is not None else "unknown"

        chart = ImageGridChart(
            rows=len(images),
            row_labels=row_labels,
            columns=1,
            column_labels=[f"{image_name} timeline"],
            cell_size=(max_width, max_height),
            cell_have_labels=True,
            border_size=2,
        )

        for row, (image, label) in enumerate(zip(images, cell_labels, strict=True)):
            match image:
                case Checkpoint():
                    color = "#a3ffcf"
                case Annotation():
                    color = "#c5a3ff"
                case _:
                    color = "#fff"

            chart.draw_cell(0, row, image=image, label=label, border_color=color)

        chart.draw()
        return chart

    #
    # Collection methods
    #

    def has(self, key: _TimelineKey) -> bool:
        return key in self._items

    __contains__ = has

    def get(self, key: _TimelineKey) -> _TimelineItem:
        return self._items[key]

    __getitem__ = get

    def set(self, key: _TimelineKey, value: _TimelineItem, *, overwrite: bool = False) -> bool:
        if key in self and not overwrite:
            return False
        self._items[key] = value
        return True

    def __iter__(self) -> Generator[_TimelineItem]:
        yield from self._items.values()

    def __len__(self):
        return len(self._items)


@dataclass(frozen=True, kw_only=True)
class _BaseTimelineItem(ImageEncodingWithToImageMixin):
    key: _TimelineKey
    label: str | None
    num: int
    width: int
    height: int

    @override
    def save(
        self,
        filename: canvas2d.FSPathLike,
        quality: float | None = None,
        *,
        unique: bool | ULID = True,
    ):
        filename = make_image_filename(filename, unique=unique, number=self.num)
        super().save(filename=filename, quality=quality)
        log_image_save(filename)


@dataclass(frozen=True, kw_only=True)
class Checkpoint(_BaseTimelineItem):
    mat: MatLike
    colorspace: _opencv_image.Colorspace
    camera_pose: CameraPose

    @override
    def to_image(self) -> canvas2d.IImageBitmap:
        return _opencv_image.OpenCVBitmapImage(mat=self.mat, colorspace=self.colorspace)


@dataclass(frozen=True, kw_only=True)
class Annotation(_BaseTimelineItem):
    key: _TimelineKey
    num: int
    label: str | None
    image: canvas2d.IImageBitmap

    @override
    def to_image(self) -> canvas2d.IImageBitmap:
        return self.image
