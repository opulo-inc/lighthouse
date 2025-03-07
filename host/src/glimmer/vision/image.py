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
from collections.abc import Generator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Self, cast, override

from cv2.typing import MatLike

from glimmer.common import canvas2d
from glimmer.common.canvas2d.internals import BaseImageBitmap, create_blank_image_data
from glimmer.common.canvas2d.ipython import display_image_from_data_url, display_image_grid
from glimmer.common.paths import sanitize_path_name
from glimmer.vision.camera_pose import CameraPose

from . import _opencv_image

type Colorspace = _opencv_image.Colorspace


class _BaseVisionImage(BaseImageBitmap):
    mat: MatLike
    colorspace: Colorspace
    camera_pose: CameraPose

    def __init__(self, *, mat: MatLike, colorspace: Colorspace, camera_pose: CameraPose | None = None):
        height, width = mat.shape[:2]

        super().__init__(width=width, height=height)

        self.mat = mat
        self.colorspace = colorspace

        if camera_pose is None:
            camera_pose = CameraPose.create_passthrough(image_size=(self.width, self.height))

        self.camera_pose = camera_pose

    @override
    def __image_data__(self) -> canvas2d.ImageData:
        mat, _ = _opencv_image.mat_convert_colorspace(self.mat, self.colorspace, "RGBA")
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
        self._checkpoints = _ImageGridList()
        self._annotations = []
        self._annotations_seq = 0

    @override
    def __copy__(self) -> Self:
        # NOTE: Does not include checkpoints.
        return self.__class__(self.mat.copy(), name=self.name, colorspace=self.colorspace, camera_pose=self.camera_pose)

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

    @override
    @classmethod
    def load(cls, filename_or_bytes: canvas2d.FSPathLike | bytes, *, camera_pose: CameraPose | None = None) -> Self:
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
    def last_annotation(self) -> VisionImageAnnotation:
        return self._annotations[-1]

    def add_checkpoint(self, label: str | None = None) -> VisionImageCheckpoint:
        if label is None:
            label = f"{len(self.checkpoints)}"

        checkpoint = VisionImageCheckpoint(
            mat=self.mat.copy(),
            colorspace=self.colorspace,
            camera_pose=self.camera_pose,
            num=len(self.checkpoints),
            label=label,
        )

        self._checkpoints.append(checkpoint)
        self._annotations_seq = 0

        return checkpoint

    def add_annotation(
        self, annotated: canvas2d.IImageBitmap | canvas2d.SupportsToImage, label: str | None = None
    ) -> VisionImageAnnotation:
        if not isinstance(annotated, canvas2d.SupportsImageEncoding):
            annotated = canvas2d.ImageBitmap(annotated)

        entry = VisionImageAnnotation(
            checkpoint=len(self._checkpoints) - 1 if self.checkpoints else None,
            num=self._annotations_seq,
            image=annotated,
            label=label,
        )
        self._annotations.append(entry)

        self._annotations_seq += 1
        return entry

    def restore_checkpoint(self, checkpoint: VisionImageCheckpoint):
        self.mat = checkpoint.mat.copy()
        self.colorspace = checkpoint.colorspace

    def save_checkpoints(self, filename: canvas2d.FSPathLike):
        for checkpoint in self.checkpoints:
            checkpoint.save(filename)

    def save_annotations(self, filename: canvas2d.FSPathLike):
        for annotation in self.annotations:
            annotation.save(filename)

    def save_all(self, filename):
        """Saves the image along with any checkpoints and annotations."""
        self.save(filename)
        self.save_checkpoints(filename)
        self.save_annotations(filename)

    def checkpoints_and_annotations(self) -> Sequence[canvas2d.SupportsImageEncoding]:
        def gen():
            yield from self.annotations_for_checkpoint(None)

            for checkpoint in self.checkpoints:
                yield checkpoint
                # Yes, this is inefficient, but it is simple and there are never enough of these to be a problem in normal
                # operation.
                yield from self.annotations_for_checkpoint(checkpoint)

        return _ImageGridList(gen())

    def annotations_for_checkpoint(
        self, checkpoint: None | int | VisionImageCheckpoint
    ) -> Generator[VisionImageAnnotation]:
        if not isinstance(checkpoint, int | None):
            checkpoint = checkpoint.num

        for annotation in self.annotations:
            if annotation.checkpoint == checkpoint:
                yield annotation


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
            num=self.num,
            label=self.label,
        )

    def _repr_html_(self):
        return display_image_from_data_url(self.to_data_url(), f"{self.num} - {self.label}")


@dataclass(frozen=True, slots=True, kw_only=True)
class VisionImageAnnotation(BaseImageBitmap):
    num: int
    label: str | None
    checkpoint: int | None
    image: canvas2d.IImageBitmap

    @override
    def __copy__(self) -> Self:
        return self.__class__(
            num=self.num,
            label=self.label,
            checkpoint=self.checkpoint,
            image=self.image,
        )

    @override
    def save(self, filename: canvas2d.FSPathLike, quality: float | None = None):
        filename = Path(filename)
        checkpoint = f"{self.checkpoint:02d}" if self.checkpoint is not None else "__"
        label = self.label if self.label is not None else ""
        filename = sanitize_path_name(filename.with_stem(f"{filename.stem}-{checkpoint}-{self.num:02d}-{label}"))
        self.image.save(filename, quality=quality)

    @override
    def __image_data__(self) -> canvas2d.ImageData:
        return self.image.__image_data__()

    @override
    def encode(self, mime_type: canvas2d.ImageMIMETypeOrAlias = "image/png", quality: float | None = None) -> bytes:
        return self.image.encode(mime_type=mime_type, quality=quality)

    def _repr_html_(self):
        return display_image_from_data_url(self.to_data_url(), f"{self.checkpoint}:{self.num} - {self.label}")


class _ImageGridList(list):
    """Custom list subclass for images/checkpoints/annotations that shows a nicely-formatted list in IPython"""

    slots = ()

    def _repr_html_(self):
        return display_image_grid(self)
