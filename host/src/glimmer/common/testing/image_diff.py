# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import operator
from pathlib import Path

import numpy as np

from glimmer.common.canvas2d import ImageBitmap, SkiaImageBitmap

from . import pytest_context, resources


def assert_images(reference: str | Path | ImageBitmap, candidate: str | Path | ImageBitmap, tolerance: float = 1):
    """Compares two images, raises an AssertionError if their mean squared error is higher than `tolerance`."""
    __tracebackhide__ = operator.methodcaller("errisinstance", ImageDiffAssertionError)

    ref_img = _ensure_image(reference)
    cand_img = _ensure_image(candidate)
    diff = ImageDiff.from_images(ref_img, cand_img)

    if diff.mean_squared_error() < tolerance:
        return True

    dst = resources.path("imagediff")
    dst.mkdir(parents=True, exist_ok=True)
    test_name = pytest_context.get_context().function.__name__
    ref_dst = dst / f"{test_name}.reference.png"
    cand_dst = dst / f"{test_name}.candidate.png"
    diff_dst = dst / f"{test_name}.diff.png"
    hl_dst = dst / f"{test_name}.highlight.png"

    ref_img.save(ref_dst)
    cand_img.save(cand_dst)
    diff.image().save(diff_dst)
    diff.highlighted().save(hl_dst)

    cwd = Path.cwd()
    rel_paths = [p.relative_to(cwd) for p in (ref_dst, cand_dst, diff_dst, hl_dst)]

    raise ImageDiffAssertionError(expected_error=tolerance, observed_error=diff.mean_squared_error(), paths=rel_paths)


class ImageDiffAssertionError(AssertionError):
    def __init__(self, expected_error: float, observed_error: float, paths: list[Path]):
        super().__init__(f"Image comparison failed, expected mean squared error {observed_error} < {expected_error}")
        self.add_note(f"See: \n{"\n".join(f"- {p}" for p in paths)}")
        self.expected_error = expected_error
        self.observed_error = observed_error
        self.paths = paths


def _ensure_image(image_or_path: str | Path | ImageBitmap | SkiaImageBitmap) -> SkiaImageBitmap:
    match image_or_path:
        case str():
            return SkiaImageBitmap.load(resources.path(image_or_path))
        case Path():
            return SkiaImageBitmap.load(image_or_path)
        case SkiaImageBitmap():
            return image_or_path
        case _:
            return SkiaImageBitmap(image_or_path)


class ImageDiff:
    def __init__(self, data):
        super().__init__()
        self.data = data

    @classmethod
    def from_images(cls, img1, img2):
        img1 = img1.as_array().astype(np.float32)
        img2 = img2.as_array().astype(np.float32)
        diff = np.abs(img2 - img1)
        return cls(diff)

    def _clip_and_convert(self):
        return np.clip(self.data, 0.0, 255.0).astype(np.uint8)

    def error(self):
        return np.sum(self.data, axis=-1, dtype=np.float32)

    def squared_error(self):
        return self.error() ** 2

    def mean_squared_error(self):
        return np.mean(self.squared_error())

    def image(self):
        return SkiaImageBitmap(self._clip_and_convert())

    def mask(self, threshold=10):
        return self.error() > threshold

    def mask_image(self, threshold=10):
        is_rgba = self.data.shape[-1] == 4
        black = np.array([0, 0, 0, 255], dtype=np.uint8) if is_rgba else np.zeros(3, dtype=np.uint8)
        white = np.full_like(black, 255, dtype=np.uint8)
        data = np.full_like(self.data, black)
        mask = self.mask(threshold=threshold)
        data[mask] = white
        return SkiaImageBitmap(data)

    def highlighted(self, threshold=10):
        data = self._clip_and_convert()
        ink = np.full(3, 255, dtype=np.uint8)
        mask = self.mask(threshold=threshold)
        data[mask, :3] ^= ink
        return SkiaImageBitmap(data)
