import cv2
import ipywidgets
import PIL.Image


def cv2img(a):
    """A helper for converting opencv images to pillow images.

    Args:
      a: np.ndarray. shape (N, M) or (N, M, 1) is an NxM grayscale image. For
        example, a shape of (N, M, 3) is an NxM BGR color image, and a shape of
        (N, M, 4) is an NxM BGRA color image.
    """
    if isinstance(a, PIL.Image.Image):
        return a

    a = a.clip(0, 255).astype("uint8")

    # cv2 stores colors as BGR; convert to RGB
    if a.ndim == 3:
        if a.shape[2] == 4:
            a = cv2.cvtColor(a, cv2.COLOR_BGRA2RGBA)
        else:
            a = cv2.cvtColor(a, cv2.COLOR_BGR2RGB)

    return PIL.Image.fromarray(a)


def image_grid(*imgs, columns=4):
    """Displays images in a dense grid, making it easier to compare and review."""
    if len(imgs) < columns:
        columns = len(imgs)

    widget_layout = ipywidgets.Layout(
        margin="0", width=f"calc({1 / columns * 100:0.2f}% - 1px)"
    )
    widgets = [
        ipywidgets.Image(
            value=cv2img(img)._repr_jpeg_(), format="jpeg", layout=widget_layout
        )
        for img in imgs
    ]

    box_layout = ipywidgets.Layout(
        display="flex",
        flex_flow="row wrap",
        flex_wrap="wrap",
        justify_content="center",
        grid_gap="1px",
        margin="0",
        border="1px solid red",
    )
    return ipywidgets.Box(children=widgets, layout=box_layout)
