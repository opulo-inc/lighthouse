# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Image container for computer vision tasks.

`VisionImage` is a wrapper over the lower-level representation of images used by various computer vision algorithms.
It extends the usual `ImageBitmap` interface with colorspaces and timelines (history tracking).

Currently this is backed by OpenCV, but is designed not to be explicitly dependent on it so that we could utilize other
libraries like scikit-image if needed.
"""

from __future__ import annotations

import os
from math import floor
from pathlib import Path
from typing import Self, override

import numpy as np
from cv2.typing import MatLike

from glimmer.common import canvas2d
from glimmer.common.canvas2d.internals import create_blank_image_data
from glimmer.common.geometry import BBox2, CameraPose

from . import _opencv_image
from .save_helpers import log_image_save, make_image_filename
from .timeline import Timeline

type Colorspace = _opencv_image.Colorspace


class VisionImage(_opencv_image.OpenCVBitmapImage, canvas2d.IImageBitmapCreator):
    name: str
    camera_pose: CameraPose
    timeline: Timeline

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

        super().__init__(mat=src, colorspace=colorspace)

        if camera_pose is None:
            camera_pose = CameraPose.create_passthrough(image_size=(self.width, self.height))

        self.name = name
        self.camera_pose = camera_pose
        self.timeline = Timeline(self)

    @override
    def __copy__(self) -> Self:
        # NOTE: Generates a new ulid and does not include the timeline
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

    # Load / save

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

    @override
    def save(self, filename: canvas2d.FSPathLike, quality: float | None = None, *, unique: bool = True):
        filename = make_image_filename(filename, unique=unique)
        super().save(filename=filename, quality=quality)
        log_image_save(filename)

    # Cropping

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

    def crop_bbox(self, bb: BBox2):
        return self.crop_corners(int(bb.x1), int(bb.y1), int(bb.x2), int(bb.y2))

    def crop_centered(self, w: int, h: int):
        cx, cy = self.width / 2, self.height / 2

        bb = BBox2.create_center_and_size((cx, cy), (w, h))

        return self.crop_xywh(floor(bb.x1), floor(bb.y1), w, h)
