# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import functools
import operator
from collections.abc import Callable
from pathlib import Path
from typing import Literal
from warnings import warn

import numpy as np
import numpy.typing as npt

from glimmer.common import resources
from glimmer.common.canvas2d import IImageBitmap, ImageBitmap
from glimmer.common.canvas2d.types import SupportsImageData

from . import expected_images, pytest_context


def assert_images(
    expected: str | Path | IImageBitmap | SupportsImageData | Literal["auto"],
    actual: str | Path | IImageBitmap | SupportsImageData,
    tolerance: float = 5,
    *,
    create_missing: bool = True,
):
    """Compares two images, raises an AssertionError if their mean squared error is higher than `tolerance`."""
    __tracebackhide__ = operator.methodcaller("errisinstance", ImageDiffAssertionError)

    if ctx := pytest_context.try_context():
        calling_fn = ctx.function.__name__
        path_lookup = functools.partial(resources.path, anchor=ctx.module)
        dst = resources.package_path("imagediff", anchor=ctx.module)
    else:
        calling_fn = "unknown"
        path_lookup = Path().absolute().joinpath
        dst = path_lookup("imagediff")

    actual_img = _ensure_image(actual, lookup=path_lookup)

    match expected:
        case "auto":
            expected_path = expected_images.expected_image_path()
        case Path():
            expected_path = expected
        case str():
            expected_path = path_lookup(expected)
        case _:
            expected_path = None

    if expected_path is not None:
        if create_missing and not expected_path.exists():
            expected_path.parent.mkdir(parents=True, exist_ok=True)
            actual_img.save(expected_path)
            warn(
                f"expected image {resources.relative_to_git_root(expected_path)} did not exist, it was created from the actual image",
                stacklevel=2,
            )
            return True

        expected_img = _ensure_image(expected_path, lookup=path_lookup)
    else:
        expected_img = _ensure_image(expected, lookup=path_lookup)

    expected_dst = expected_path or dst / f"{calling_fn}.expected.png"
    actual_dst = dst / f"{calling_fn}.actual.png"
    diff_dst = dst / f"{calling_fn}.diff.png"
    hl_dst = dst / f"{calling_fn}.highlight.png"
    cwd = Path.cwd()
    rel_paths = [
        resources.relative_to_git_root(p.relative_to(cwd)) for p in (expected_dst, actual_dst, diff_dst, hl_dst)
    ]

    diff = None
    save_images = True

    try:
        diff = ImageDiff.from_images(expected_img, actual_img)
        mse = diff.mean_squared_error()

        if mse < tolerance:
            save_images = False
            return True

        raise ImageDiffMSEAssertionError(expected_error=tolerance, observed_error=mse, paths=rel_paths)

    except ValueError as err:
        raise ImageDiffSizeAssertionError(err.args[0], paths=rel_paths) from err

    finally:
        if save_images:
            dst.mkdir(parents=True, exist_ok=True)

            actual_img.save(actual_dst)

            if expected_path is None:
                expected_img.save(expected_dst)

            if diff is not None:
                diff.image().save(diff_dst)
                diff.highlighted().save(hl_dst)


class ImageDiffAssertionError(AssertionError):
    def __init__(self, msg: str, paths: list[Path]):
        super().__init__(msg)
        self.add_note(f"See: \n{'\n'.join(f'- {p}' for p in paths)}")
        self.paths = paths


class ImageDiffSizeAssertionError(ImageDiffAssertionError):
    def __init__(self, msg: str, paths: list[Path]):
        super().__init__(msg, paths)


class ImageDiffMSEAssertionError(ImageDiffAssertionError):
    def __init__(self, expected_error: float, observed_error: float, paths: list[Path]):
        super().__init__(
            f"Image comparison failed, expected mean squared error {observed_error} < {expected_error}", paths=paths
        )
        self.expected_error = expected_error
        self.observed_error = observed_error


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

        if img1_data.shape != img2_data.shape:
            msg = f"images are different sizes: {img1.width}x{img1.height} vs {img2.width}x{img2.height}"
            raise ValueError(msg)

        diff = np.abs(img2_data - img1_data)
        return cls(diff)

    def _clip_and_convert(self):
        data = np.clip(self.data, 0.0, 255.0).astype(np.uint8)
        # Set alpha channel so that differences are actually visible.
        data[:, :, 3] = 255
        return data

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
