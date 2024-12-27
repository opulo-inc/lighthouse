# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Optional IPython functionality"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from glimmer.common.canvas2d.internals import create_data_url

from .default import ImageBitmap
from .types import ImageData, SupportsImageEncoding, SupportsToImage

type DisplayableImage = SupportsImageEncoding | SupportsToImage | ImageData
type DisplayableImageSequence = Sequence[DisplayableImage]
type DisplayableImageMapping = Mapping[str, DisplayableImage]


def display_image_grid(imgs: DisplayableImage | DisplayableImageSequence | DisplayableImageMapping, columns=3):
    """Displays images in a dense grid, making it easier to compare and review."""
    if not isinstance(imgs, Sequence | Mapping):
        imgs = [imgs]

    columns = min(len(imgs), columns)

    if isinstance(imgs, Sequence):
        img_iter = ((str(n), v) for n, v in enumerate(imgs))
    else:
        img_iter = imgs.items()

    imgs_as_html = [display_image(img, label) for label, img in img_iter]

    return _HTML(f"""
        <div style="margin-block: auto; display: grid; grid-template-columns: repeat({columns}, 1fr); gap: 0.25rem;">
            {"".join(imgs_as_html)}
        </div>
    """)


def display_image(img: DisplayableImage, label: str | None = None):
    """Displays an image by encoding it into a data URL and optionally adding a label."""

    if hasattr(img, "_repr_html_"):
        return img._repr_html_()  # pyright: ignore[reportAttributeAccessIssue]

    if isinstance(img, SupportsToImage):
        data_url = img.to_image().to_data_url()

    elif isinstance(img, SupportsImageEncoding):
        data_url = img.to_data_url()

    elif hasattr(img, "_repr_png_"):
        png_data = img._repr_png_  # pyright: ignore[reportAttributeAccessIssue]
        data_url = create_data_url(mime_type="image/png", data=png_data)

    else:
        data_url = ImageBitmap(img).to_data_url()

    return display_image_from_data_url(data_url=data_url, label=label)


def display_image_from_data_url(data_url: str, label: str | None = None):
    return display_figure(f"""<img style="display: block" src="{data_url}">""", caption=label)


def display_figure(contents: str, caption: str | _HTML | None = None):
    """Lower-level helper to render a <figure> element."""
    match caption:
        case _HTML():
            pass
        case None:
            caption = ""
        case str():
            caption = f"""<figcaption style="text-align: center;">{caption}</figcaption>"""

    return _HTML(f"""
        <figure style="display: flex; flex-flow: column; justify-content: center; margin: 0;">
            {contents}
            {caption}
        </figure>
    """)


class _HTML(str):
    __slots__ = ()

    def _repr_html_(self):
        return self
