# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Optional IPython functionality"""

try:
    import ipywidgets  # type: ignore
except ImportError:
    ipywidgets = None

from collections.abc import Sequence

from .default import ImageBitmap
from .types import SupportsImageEncoding, SupportsToImage


def image_grid(*imgs, columns=4, labels: Sequence[str] | None = None):
    """Displays images in a dense grid, making it easier to compare and review."""
    if ipywidgets is None:
        msg = "ipywidgets is unavailable"
        raise RuntimeError(msg)

    columns = min(len(imgs), columns)

    converted_images = []
    for img in imgs:
        if isinstance(img, SupportsToImage):
            img = img.to_image()  # noqa: PLW2901
        elif isinstance(img, SupportsImageEncoding):
            converted_images.append(img)
        else:
            converted_images.append(ImageBitmap(img))

    widget_layout = ipywidgets.Layout(
        margin="0",
        width=f"calc({1 / columns * 100:0.2f}% - 1px)",
        display="flex",
        flex_flow="column",
        justify_content="center",
    )

    if not labels:
        widgets = [ipywidgets.Image(value=img._repr_png_(), format="png", layout=widget_layout) for img in imgs]

    else:
        widgets = [
            ipywidgets.Box(
                children=[
                    ipywidgets.Image(value=img._repr_png_(), format="png"),
                    ipywidgets.Label(value=label),
                ],
                layout=widget_layout,
            )
            for img, label in zip(imgs, labels, strict=True)
        ]

    box_layout = ipywidgets.Layout(
        display="flex",
        flex_flow="row wrap",
        flex_wrap="wrap",
        justify_content="center",
        grid_gap="1px",
        margin="0",
        border="1px solid transparent",
    )
    return ipywidgets.Box(children=widgets, layout=box_layout)
