# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import weakref
from collections.abc import Callable, Generator, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, overload, override

import numpy as np
from cv2.typing import MatLike
from ulid import ULID

from glimmer.common import canvas2d
from glimmer.common.canvas2d.internals import ImageEncodingWithToImageMixin
from glimmer.common.canvas2d.types import IImageBitmap
from glimmer.common.geometry import CameraPose
from glimmer.common.lazy_dict import LazyDict

from . import _opencv_image
from .image_grid_chart import ImageGridChart
from .save_helpers import log_image_save, make_image_filename

type TimelineItem = Checkpoint | Annotation
type TimelineKey = str | int
type ImageOrSupportsToImage = canvas2d.IImageBitmap | canvas2d.SupportsToImage
type LazyImageOrSupportsToImage = Callable[[], ImageOrSupportsToImage]
type AnnotationImageLike = LazyImageOrSupportsToImage | ImageOrSupportsToImage

if TYPE_CHECKING:
    from .image import VisionImage


class Timeline:
    """Timeline provides a history for `VisionImage`, extremely useful for keeping track of how an image goes through
    different stages of image processing and analysis."""

    _image: weakref.ReferenceType[VisionImage]
    _items: LazyDict[TimelineKey, TimelineItem]

    def __init__(self, image: VisionImage):
        super().__init__()
        self._image = weakref.ref(image)
        self._items = LazyDict()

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
        key: TimelineKey | None = None,
        label: str | None = None,
        overwrite: bool = False,
    ) -> TimelineKey: ...
    @overload
    def add(
        self,
        *,
        annotation: AnnotationImageLike,
        key: TimelineKey | None = None,
        label: str | None = None,
        overwrite: bool = False,
    ) -> TimelineKey: ...
    def add(
        self,
        *,
        annotation: AnnotationImageLike | None = None,
        key: TimelineKey | None = None,
        label: str | None = None,
        overwrite: bool = False,
    ) -> TimelineKey:
        """Add a checkpoint or annotation."""
        if annotation is not None:
            return self.add_annotation(annotation, key=key, label=label, overwrite=overwrite)
        return self.add_checkpoint(key=key, label=label, overwrite=overwrite)

    #
    # Checkpoints
    #

    def add_checkpoint(
        self, *, key: TimelineKey | None = None, label: str | None = None, overwrite: bool = False
    ) -> TimelineKey:
        if key is None:
            key = len(self)

        if not overwrite and key in self:
            return key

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

        return key

    def get_checkpoint(self, key: TimelineKey) -> Checkpoint:
        checkpoint = self.get(key)
        if not isinstance(checkpoint, Checkpoint):
            msg = f"Expected Checkpoint, got {type(checkpoint).__name__} for key {key!r}"
            raise TypeError(msg)
        return checkpoint

    def checkpoint_keys(self) -> tuple[TimelineKey, ...]:
        return tuple(key for key, value in self._items.lazy_items() if isinstance(value, Checkpoint))

    def checkpoints(self) -> Mapping[TimelineKey, Checkpoint]:
        return {key: value for key, value in self._items.items() if isinstance(value, Checkpoint)}

    def restore(self, key_or_checkpoint: TimelineKey | Checkpoint) -> None:
        checkpoint = key_or_checkpoint if isinstance(key_or_checkpoint, Checkpoint) else self[key_or_checkpoint]
        assert isinstance(checkpoint, Checkpoint)

        image = self._image_or_raise()

        image.mat = checkpoint.mat.copy()
        image.colorspace = checkpoint.colorspace

    def start(self) -> Checkpoint:
        """Gets the very first checkpoint, creating it if necessary."""
        if "start" in self.checkpoint_keys():
            return self.get_checkpoint("start")

        key = self.add_checkpoint(key="start", label="start")
        checkpoint = self.get_checkpoint(key)

        assert checkpoint is not None, "checkpoint should have been created"
        return checkpoint

    def end(self) -> Checkpoint | VisionImage:
        """Returns the last checkpoint or the current image."""
        keys = self.checkpoint_keys()
        if not keys:
            return self._image_or_raise()
        return self.get_checkpoint(keys[-1])

    #
    # Annotations
    #

    def add_annotation(
        self,
        annotation: AnnotationImageLike,
        *,
        key: TimelineKey | None = None,
        label: str | None = None,
        overwrite: bool = False,
    ) -> TimelineKey:
        if key is None:
            key = len(self)

        if not overwrite and key in self:
            return key

        if callable(annotation):
            entry = _LazyAnnotation(
                num=len(self),
                key=key,
                label=label,
                fn=annotation,
            )

        else:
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

        return key

    def get_annotation(self, key) -> Annotation:
        annotation = self.get(key)
        if not isinstance(annotation, Annotation):
            msg = f"Expected Annotation, got {type(annotation).__name__} for key {key!r}"
            raise TypeError(msg)
        return annotation

    def annotations(self) -> Mapping[TimelineKey, Annotation]:
        return {key: value for key, value in self._items.items() if isinstance(value, Annotation)}

    def annotation_keys(self) -> tuple[TimelineKey, ...]:
        return tuple(key for key, value in self._items.lazy_items() if isinstance(value, Annotation | _LazyAnnotation))

    def last_annotation(self) -> Annotation:
        keys = self.annotation_keys()
        assert keys
        return self.get_annotation(keys[-1])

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

    def has(self, key: TimelineKey) -> bool:
        return key in self._items

    __contains__ = has

    def get(self, key: TimelineKey) -> TimelineItem:
        return self._items[key]

    __getitem__ = get

    def __iter__(self) -> Generator[TimelineItem]:
        yield from self._items.values()

    def __len__(self):
        return len(self._items)


@dataclass(frozen=True, kw_only=True)
class _BaseTimelineItem(ImageEncodingWithToImageMixin):
    key: TimelineKey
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


@dataclass(frozen=True, kw_only=True, slots=True)
class Checkpoint(_BaseTimelineItem):
    mat: MatLike
    colorspace: _opencv_image.Colorspace
    camera_pose: CameraPose

    @override
    def to_image(self) -> canvas2d.IImageBitmap:
        return _opencv_image.OpenCVBitmapImage(mat=self.mat, colorspace=self.colorspace)


@dataclass(frozen=True, kw_only=True)
class Annotation(_BaseTimelineItem):
    image: IImageBitmap

    @override
    def to_image(self) -> canvas2d.IImageBitmap:
        return self.image


@dataclass(frozen=True, kw_only=True)
class _LazyAnnotation:
    key: TimelineKey
    label: str | None
    num: int
    fn: LazyImageOrSupportsToImage

    def __call__(self) -> Annotation:
        image = self.fn()

        if not isinstance(image, canvas2d.SupportsImageEncoding):
            image = canvas2d.ImageBitmap(image)

        return Annotation(
            key=self.key,
            num=self.num,
            label=self.label,
            width=image.width,
            height=image.height,
            image=image,
        )
