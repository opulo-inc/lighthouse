# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import numpy as np

from glimmer.common import resources
from glimmer.common.canvas2d import ImageBitmap
from glimmer.common.testing.image_diff import assert_images
from glimmer.vision._test_helpers import load_coins_image

from .image import VisionImage


def red_4x4():
    return VisionImage.load(resources.path("images/red-4x4.png"))


def test_basics(tmp_path):
    img = load_coins_image()

    assert len(img.timeline) == 0

    img.timeline.add(annotation=ImageBitmap.create(4, 4, fill="#0f0"), label="annotation without checkpoint")
    img.timeline.add(key="first")
    img.timeline.add(key="second")
    img.timeline.add(annotation=ImageBitmap.create(4, 4, fill="#ff0"), label="annotation for second checkpoint")
    img.timeline.add(annotation=ImageBitmap.create(4, 4, fill="#0ff"))

    assert len(img.timeline.checkpoints()) == 2
    assert len(img.timeline.annotations()) == 3
    assert len(img.timeline) == 5

    # Save the timeline and check that it saves everything.
    img.timeline.save_items(tmp_path / "red.png", unique=False)

    assert (tmp_path / "red-00-annotation-without-checkpoint.png").exists()
    assert (tmp_path / "red-01-first.png").exists()
    assert (tmp_path / "red-02-second.png").exists()
    assert (tmp_path / "red-03-annotation-for-second-checkpoint.png").exists()
    assert (tmp_path / "red-04.png").exists()

    # Save the timeline as a single chart.
    chart = img.timeline.save_chart(tmp_path / "chart.png")

    assert_images("auto", chart)


def test_start_end(tmp_path):
    img = red_4x4()

    assert img.timeline.end() is img

    start = img.timeline.start()
    assert img.timeline.start() is start, "should not create a new start checkpoint"
    assert img.timeline.end() is start


def test_restore(tmp_path):
    img = red_4x4()

    start = img.timeline.start()
    assert img.mat is not start.mat
    assert np.array_equal(img.mat, start.mat)

    img.mat[::] = (255, 0, 0)

    assert not np.array_equal(img.mat, start.mat)

    img.timeline.restore("start")
    assert img.mat is not start.mat, "should copy the checkpoint's mat"
    assert np.array_equal(img.mat, start.mat)
