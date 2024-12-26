# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import operator
from collections.abc import Callable
from pathlib import Path
from warnings import warn

import numpy as np
import numpy.typing as npt

from glimmer.common.canvas2d import IImageBitmap, ImageBitmap
from glimmer.common.canvas2d.types import SupportsImageData

from . import pytest_context, resources


def assert_images(
    reference: str | Path | IImageBitmap | SupportsImageData,
    candidate: str | Path | IImageBitmap | SupportsImageData,
    tolerance: float = 1,
    *,
    create_missing: bool = True,
):
    """Compares two images, raises an AssertionError if their mean squared error is higher than `tolerance`."""
    __tracebackhide__ = operator.methodcaller("errisinstance", ImageDiffAssertionError)

    if ctx := pytest_context.try_context():
        calling_fn = ctx.function.__name__
        path_lookup = resources.path
    else:
        calling_fn = "unknown"
        path_lookup = Path().absolute().joinpath

    cand_img = _ensure_image(candidate, lookup=path_lookup)

    ref_path = path_lookup(reference) if isinstance(reference, str | Path) else None
    if create_missing and ref_path is not None and not ref_path.exists():
        cand_img.save(ref_path)
        warn(f"reference image {reference} did not exist, it was re-created from the candidate", stacklevel=2)
        return True

    ref_img = _ensure_image(reference, lookup=path_lookup)
    diff = ImageDiff.from_images(ref_img, cand_img)
    mse = diff.mean_squared_error()

    if mse < tolerance:
        return True

    dst = path_lookup("imagediff")
    dst.mkdir(parents=True, exist_ok=True)
    ref_dst = dst / f"{calling_fn}.reference.png"
    cand_dst = dst / f"{calling_fn}.candidate.png"
    diff_dst = dst / f"{calling_fn}.diff.png"
    hl_dst = dst / f"{calling_fn}.highlight.png"

    ref_img.save(ref_dst)
    cand_img.save(cand_dst)
    diff.image().save(diff_dst)
    diff.highlighted().save(hl_dst)

    cwd = Path.cwd()
    rel_paths = [p.relative_to(cwd) for p in (ref_dst, cand_dst, diff_dst, hl_dst)]

    raise ImageDiffAssertionError(expected_error=tolerance, observed_error=mse, paths=rel_paths)


class ImageDiffAssertionError(AssertionError):
    def __init__(self, expected_error: float, observed_error: float, paths: list[Path]):
        super().__init__(f"Image comparison failed, expected mean squared error {observed_error} < {expected_error}")
        self.add_note(f"See: \n{"\n".join(f"- {p}" for p in paths)}")
        self.expected_error = expected_error
        self.observed_error = observed_error
        self.paths = paths


def _ensure_image(
    image_or_path: str | Path | ImageBitmap | SupportsImageData, lookup: Callable[[str], Path] = Path
) -> ImageBitmap:
    match image_or_path:
        case str():
            path = lookup(image_or_path)
            return ImageBitmap.load(path)
        case Path():
            return ImageBitmap.load(image_or_path)
        case ImageBitmap():
            return image_or_path
        case _:
            return ImageBitmap(image_or_path)


class ImageDiff:
    def __init__(self, data: npt.NDArray[np.float64]):
        super().__init__()
        self.data = data

    @classmethod
    def from_images(cls, img1: IImageBitmap, img2: IImageBitmap):
        img1_data = img1.data().astype(np.float64)
        img2_data = img2.data().astype(np.float64)
        diff = np.abs(img2_data - img1_data)
        return cls(diff)

    def _clip_and_convert(self):
        return np.clip(self.data, 0.0, 255.0).astype(np.uint8)

    def error(self):
        return np.sum(self.data, axis=-1)

    def squared_error(self):
        return np.pow(self.error(), 2)

    def mean_squared_error(self) -> np.float64:
        return np.mean(self.squared_error(), dtype=np.float64)

    def image(self):
        return ImageBitmap(self._clip_and_convert())

    def mask(self, threshold=10):
        return self.error() > threshold

    def mask_image(self, threshold=10):
        is_rgba = self.data.shape[-1] == 4
        black = np.array([0, 0, 0, 255], dtype=np.uint8) if is_rgba else np.zeros(3, dtype=np.uint8)
        white = np.full_like(black, 255, dtype=np.uint8)
        data = np.full_like(self.data, black)
        mask = self.mask(threshold=threshold)
        data[mask] = white
        return ImageBitmap(data)

    def highlighted(self, threshold=10):
        data = self._clip_and_convert()
        ink = np.full(3, 255, dtype=np.uint8)
        mask = self.mask(threshold=threshold)
        data[mask, :3] ^= ink
        return ImageBitmap(data)


if __name__ == "__main__":
    import sys

    img1, img2 = sys.argv[1:]

    assert_images(img1, img2)
