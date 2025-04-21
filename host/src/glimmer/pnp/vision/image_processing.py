# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol, override

from glimmer.common.dataclasses_ext import shallow_asdict
from glimmer.vision import (
    VisionImage,
    filters,
    morphology,
)


class PreprocessImageFn(Protocol):
    def __call__(self, image: VisionImage) -> VisionImage: ...


@dataclass(kw_only=True, slots=True)
class ImagePreprocessor(PreprocessImageFn):
    """Wrapper for `preprocess_image()` that gathers parameters ahead of time. Essentially a fancy `functools.partial()`."""

    crop_size: int | Literal["square"] | None = None
    threshold_distribution: float | None = None
    morph_opening: bool = False
    morph_shape: Literal["rect", "circle"] = "circle"
    morph_size: int = 3
    morph_iterations: int = 3
    create_checkpoints: bool = False

    @override
    def __call__(self, image: VisionImage) -> VisionImage:
        return preprocess_image(image, **shallow_asdict(self))


def preprocess_image(
    image: VisionImage,
    *,
    crop_size: int | Literal["square"] | None = None,
    threshold_distribution: float | None = None,
    morph_opening: bool = False,
    morph_shape: Literal["rect", "circle"] = "circle",
    morph_size: int = 3,
    morph_iterations: int = 3,
    create_checkpoints: bool = False,
) -> VisionImage:
    """A general image preprocessor for preparing images for various detection methods, as most need roughly similar
    image prep. By default, this just converts the image to grayscale, but additional filters can be applied."""
    image.timeline.start()
    image.to_grayscale()

    if crop_size:
        if crop_size == "square":
            crop_size = min(image.width, image.height)

        image.crop_centered(crop_size, crop_size)

    if create_checkpoints:
        image.timeline.add(label="grayscale + crop")

    if threshold_distribution is not None:
        filters.threshold_distribution(image, p=threshold_distribution)
        if create_checkpoints:
            image.timeline.add(label="threshold")

    if morph_opening and morph_iterations > 0 and morph_size > 0:
        shape_fn = morphology.rect if morph_shape == "rect" else morphology.ellipse
        shape = shape_fn(size=morph_size)
        morphology.opening(image, footprint=shape, iterations=morph_iterations)
        if create_checkpoints:
            image.timeline.add(label="opening")

    return image
