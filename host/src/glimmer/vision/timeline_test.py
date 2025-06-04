# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from collections.abc import Callable
from dataclasses import dataclass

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

    assert (tmp_path / "red-00.png").exists()
    assert (tmp_path / "red-01.png").exists()
    assert (tmp_path / "red-02.png").exists()
    assert (tmp_path / "red-03.png").exists()
    assert (tmp_path / "red-04.png").exists()

    # Save the timeline as a single chart.
    chart = img.timeline.save_chart(tmp_path / "chart.png", unique=False)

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


def test_lazy_annotations():
    img = red_4x4()

    make_annotation_1 = TrackedCallable(lambda: ImageBitmap.create(4, 4, fill="#0f0"))
    make_annotation_2 = TrackedCallable(lambda: ImageBitmap.create(4, 4, fill="#0f0"))

    img.timeline.add(annotation=make_annotation_1, label="lazy annotation 1")
    img.timeline.add(annotation=make_annotation_2, label="lazy annotation 1")

    assert make_annotation_1.calls == 0, "should not reify the annotation on add()"

    keys = img.timeline.annotation_keys()
    assert len(keys) == 2
    assert make_annotation_1.calls == 0, "should not reify the annotation on annotation_keys()"

    assert img.timeline.last_annotation()
    assert make_annotation_1.calls == 0, "should not reify the first annotation on last_annotation()"
    assert make_annotation_2.calls == 1, "should reify the last annotation on last_annotation()"

    assert len(img.timeline.annotations()) == 2
    assert make_annotation_1.calls == 1, "should reify the first annotation on annotations()"
    assert make_annotation_2.calls == 1, "should not call the second annotation again on annotations()"


@dataclass(slots=True)
class TrackedCallable[**P, R]:
    func: Callable[P, R]
    calls: int = 0

    def __call__(self, *args, **kwargs):
        self.calls += 1
        return self.func(*args, **kwargs)
