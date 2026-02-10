# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from .internals import FontInfo, create_blank_image_data, image_mime_type_from_path
from .skia import SkiaImageBitmap


def test_font_info():
    assert FontInfo.from_css("10px Arial") == FontInfo(
        style="normal",
        weight="normal",
        families=["Arial"],
        size=10,
    )
    assert FontInfo.from_css("10px Times New Roman") == FontInfo(
        style="normal",
        weight="normal",
        families=["Times New Roman"],
        size=10,
    )
    assert FontInfo.from_css('10px "Times New Roman"') == FontInfo(
        style="normal",
        weight="normal",
        families=["Times New Roman"],
        size=10,
    )
    assert FontInfo.from_css("bold 10px Arial") == FontInfo(
        style="normal",
        weight="bold",
        families=["Arial"],
        size=10,
    )
    assert FontInfo.from_css("italic bold 10px Arial") == FontInfo(
        style="italic",
        weight="bold",
        families=["Arial"],
        size=10,
    )
    assert FontInfo.from_css("italic 10px Arial") == FontInfo(
        style="italic",
        weight="normal",
        families=["Arial"],
        size=10,
    )
    assert FontInfo.from_css('10px Arial, Roboto, "Times New Roman"') == FontInfo(
        style="normal",
        weight="normal",
        families=["Arial", "Roboto", "Times New Roman"],
        size=10,
    )


def test_image_mime_type_from_path():
    assert image_mime_type_from_path("test.png") == "image/png"
    assert image_mime_type_from_path("TEST.PNG") == "image/png"
    assert image_mime_type_from_path("test.jpg") == "image/jpeg"
    assert image_mime_type_from_path("test.jpeg") == "image/jpeg"
    assert image_mime_type_from_path("test.webp") == "image/webp"

    with pytest.raises(ValueError, match=r"\.mp4"):
        image_mime_type_from_path("test.mp4")


def test_create_blank_image_data():
    data = create_blank_image_data(10, 20, (1, 0, 1, 1))
    img = SkiaImageBitmap(data)
    assert img.width == 10
    assert img.height == 20
