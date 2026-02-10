# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Filters (blur, threshold, etc.)"""

from typing import Literal

import cv2
import cv2.ximgproc
import numpy as np
import numpy.typing as npt

from glimmer.vision._opencv_image import mat_convert_colorspace

from .image import VisionImage


def blur_median(image: VisionImage, ksize: int) -> VisionImage:
    ksize |= 1  # Ensure ksize is an odd integer
    cv2.medianBlur(src=image.mat, ksize=ksize, dst=image.mat)
    return image


def blur_gaussian(image: VisionImage, ksize: int, sigma: float = 0) -> VisionImage:
    ksize |= 1  # Ensure ksize is an odd integer
    cv2.GaussianBlur(src=image.mat, ksize=(ksize, ksize), sigmaX=sigma, sigmaY=sigma, dst=image.mat)
    return image


def edge_preserving_filter(image: VisionImage, sigma_s: float = 60, sigma_r: float = 0.2) -> VisionImage:
    """Edge-aware smoothing filter.

    Refs:
    - https://docs.opencv.org/4.11.0/df/dac/group__photo__render.html#gafaee2977597029bc8e35da6e67bd31f7
    """
    cv2.edgePreservingFilter(
        image.mat,
        dst=image.mat,
        flags=cv2.NORMCONV_FILTER,
        sigma_s=sigma_s,
        sigma_r=sigma_r,
    )
    return image


def threshold_sauvola(image: VisionImage, window_size: int = 15, k: float = 0.2, r: int = 127) -> VisionImage:
    """Local thresholding using Sauvola's technique, great for thresholding images such as black text on white paper.

    - `window_size` determines how many pixels around a given pixel are included in its thresholding calculation.
       higher values tend towards global thresholding, while lower values produce more local thresholding.
    - `k` is the weight of standard deviation. It should be between 0 and 1, lower values reduce the influence of
       neighboring pixels while higher values increase it.
    - `r` is an optional parameter specifying the maximum standard deviation.

    Refs:
    - https://docs.opencv.org/4.10.0/df/d2d/group__ximgproc.html#gab042a5032bbb85275f1fd3e04e7c7660
    - https://scikit-image.org/docs/0.24.x/api/skimage.filters.html#skimage.filters.threshold_sauvola
    """
    window_size |= 1

    image = image.to_grayscale()

    thresh = cv2.ximgproc.niBlackThreshold(
        image.mat,
        maxValue=1.0,
        type=cv2.THRESH_BINARY,
        blockSize=window_size | 1,
        k=k,
        binarizationMethod=cv2.ximgproc.BINARIZATION_SAUVOLA,
        r=r,
    )
    image.mat = thresh.astype(np.uint8) * np.uint8(255)

    return image


def threshold_binary(image: VisionImage, threshold: int) -> VisionImage:
    """Applies a simple binary threshold to the image, converting to grayscale if necessary."""
    image.to_grayscale()

    _, mat = cv2.threshold(
        image.mat,
        threshold,
        255,
        cv2.THRESH_BINARY,
    )
    image.mat = mat

    return image


def threshold_otsu(image: VisionImage) -> tuple[VisionImage, float]:
    """Calculates the image threshold using Otsu's method and applies binary thresholding.

    Returns the image along with the calculated threshold.

    See:
    - https://scikit-image.org/docs/stable/api/skimage.filters.html#skimage.filters.threshold_otsu
    - https://docs.opencv.org/4.11.0/d7/d1b/group__imgproc__misc.html#gae8a4a146d1ca78c626a53577199e9c57
    """
    image.to_grayscale()

    otsu, mat = cv2.threshold(
        image.mat,
        0,
        255,
        cv2.THRESH_BINARY | cv2.THRESH_OTSU,
    )
    image.mat = mat

    return image, otsu


def threshold_adaptive_otsu(image: VisionImage) -> tuple[VisionImage, float]:
    """Adaptive version of `threshold_otsu` intended to better preserve strong edges.

    Returns the image along with the calculated threshold.

    Based on "A Novel Industrial Chip Parameters Identification Method Based on Cascaded Region Segmentation for
    Surface-Mount Equipment" IEEE TRANSACTIONS ON INDUSTRIAL ELECTRONICS, VOL. 69, NO. 5, MAY 2022.
    https://doi.org/10.1109/TIE.2021.3082072
    """
    image.to_grayscale()

    # Determine the adaptive threshold for FAST.
    # First step - create four shifted versions of the source image
    shift_amount = 3
    up_mat = np.roll(image.mat, (-shift_amount, 0), (0, 1))
    down_mat = np.roll(image.mat, (shift_amount, 0), (0, 1))
    left_mat = np.roll(image.mat, (0, -shift_amount), (0, 1))
    right_mat = np.roll(image.mat, (0, shift_amount), (0, 1))

    # Second step - subtract shifted images from source image and run Otsu's thresholding on the difference.
    shifted_otsu_thresholds = []
    for mat in (up_mat, down_mat, left_mat, right_mat):
        cv2.subtract(image.mat, mat, mat)
        otsu, _ = cv2.threshold(
            mat,
            0,
            255,
            # TODO: Use cv2.THRESH_DRYRUN once 4.12 is available.
            cv2.THRESH_BINARY | cv2.THRESH_OTSU,
            mat,
        )
        shifted_otsu_thresholds.append(otsu)

    # Third step - take the mean of the shifted thresholds as the adaptive threshold.
    otsu_auto = np.mean(shifted_otsu_thresholds, dtype=float)

    cv2.threshold(
        image.mat,
        int(otsu_auto),
        255,
        cv2.THRESH_BINARY,
        image.mat,
    )

    return image, otsu_auto


def threshold_distribution(image: VisionImage, p: float = 0.5) -> tuple[VisionImage, int]:
    """Thresholds the image based on the distribution of pixel values, so that the brightest pixels are kept.

    Converts the input image to grayscale, computes its histogram, and determines a threshold value so that a
    specified percentile of the histogram is below this threshold. The higher `p`, the less dark pixels are kept.
    """
    image.to_grayscale()

    hist = histogram(image, bins=256)

    # Normalizes histogram, equivalent to np.histogram with density=True.
    hist /= hist.sum()

    # Each bin of the cumulative histogram represents the fraction of pixels with intensity <= bin.
    cum_hist = np.cumsum(hist)

    # Find the threshold value that corresponds to the specified percentile by figuring out which bucket it falls into,
    # note the -1 to account for histogram edges. That adjustment specifically handles the case where the percentile
    # would result in a threshold of 255.
    t_index = np.searchsorted(cum_hist, p) - 1
    t = max(0, min(254, int(t_index)))

    image = threshold_binary(image, t)

    return image, t


def adjust_gamma(image: VisionImage, gamma: float = 1.0, gain: float = 1.0) -> VisionImage:
    """Basic filter that implements gamma correction.

    `gamma > 1.0` will darken the image, `gamma < 1.0` will brighten the image.

    Refs:
    - https://scikit-image.org/docs/stable/api/skimage.exposure.html#skimage.exposure.adjust_gamma
    """
    lut = 255 * gain * (np.linspace(0, 1, 256) ** gamma)
    lut = np.minimum(np.rint(lut), 255).astype("uint8")
    image.mat = lut[image.mat]  # pyright: ignore[reportCallIssue, reportArgumentType] - this is fine, pyright just doesn't like it
    return image


def rescale_intensity(
    image: VisionImage,
    *,
    in_range: Literal["image"] | tuple[int, int] = "image",
    out_range: tuple[int, int] | None = None,
):
    """Basic filter that implements contrast stretching.

    Refs:
    - https://scikit-image.org/docs/stable/api/skimage.exposure.html#skimage.exposure.rescale_intensity
    """
    imgmat = image.mat

    if in_range == "image":
        in_range = np.min(imgmat), np.max(imgmat)  # pyright: ignore[reportAssignmentType]

    if out_range is None:
        out_range = (0, 255)

    imin, imax = map(float, in_range)
    omin, omax = map(float, out_range)

    imgmat = np.clip(imgmat, imin, imax)

    imgmat = (imgmat - imin) / (imax - imin)

    imgmat = (imgmat * (omax - omin) + omin).astype(np.uint8)

    image.mat = imgmat

    return image


def histogram(image: VisionImage, *, bins: int = 256) -> npt.NDArray[np.float32]:
    """Returns the luminance histogram for the image. Color images are treated as grayscale."""
    mat, _ = mat_convert_colorspace(image.mat, image.colorspace, "GRAY")

    hist = cv2.calcHist(
        images=[mat],
        channels=[0],
        mask=None,
        histSize=[bins],
        ranges=[0, 256],
    )
    return hist.flatten().astype(np.float32)


def add_camera_noise(
    image: VisionImage, shot_noise: float = 0.02, gaussian_noise: float = 0.02, speckle_noise=0.02, seed=9873
):
    # Extremely simple approximations here.
    # For further reading:
    # - https://kmdouglass.github.io/posts/modeling-noise-for-image-simulations/
    # - https://scikit-image.org/docs/stable/api/skimage.util.html#skimage.util.random_noise

    rng = np.random.default_rng(seed)
    image.to_rgb()

    rgb_f = image.mat.astype("float") / 255.0

    shot_noise_ = rng.poisson(rgb_f)
    rgb_f += shot_noise_ * shot_noise

    gaussian_noise_ = rng.normal(0.0, gaussian_noise, rgb_f.shape)
    rgb_f += gaussian_noise_

    speckle_noise_ = rng.normal(0.0, speckle_noise, rgb_f.shape)
    rgb_f = rgb_f + rgb_f * speckle_noise_

    rgb = np.clip(rgb_f * 255, 0, 255).astype(np.uint8)

    image.mat = rgb
    return image
