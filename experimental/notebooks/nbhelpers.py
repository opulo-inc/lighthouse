import ipywidgets
from glimmer.common.canvas2d import IImageBitmap, ImageBitmap


def image_grid(*imgs, columns=4):
    """Displays images in a dense grid, making it easier to compare and review."""
    if len(imgs) < columns:
        columns = len(imgs)

    converted_images = []
    for img in imgs:
        if hasattr(img, "_repr_png_"):
            converted_images.append(img)
        if isinstance(img, IImageBitmap):
            converted_images.append(img)
        else:
            converted_images.append(ImageBitmap(img))

    widget_layout = ipywidgets.Layout(
        margin="0", width=f"calc({1 / columns * 100:0.2f}% - 1px)"
    )
    widgets = [
        ipywidgets.Image(value=img._repr_png_(), format="png", layout=widget_layout)
        for img in imgs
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
