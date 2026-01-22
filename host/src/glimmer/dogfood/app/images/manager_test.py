# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from pathlib import Path

import pytest

from glimmer.common import canvas2d
from glimmer.dogfood.common.lifespan import lifespan

from .manager import Manager


def test_basics(tmp_path: Path):
    manager = Manager(root=tmp_path, max_in_memory=2)

    # Add images, the third one should evict the first.
    img1 = canvas2d.ImageBitmap.create(1, 1)
    ref1 = manager.save(img1)

    img2 = canvas2d.ImageBitmap.create(2, 2)
    ref2 = manager.save(img2)

    img3 = canvas2d.ImageBitmap.create(3, 3)
    ref3 = manager.save(img3)

    # Image refs should be hashable
    assert hash(ref1) is not None

    # All images should be on disk now, but only the first two should be in memory.
    assert ref1.path.exists()
    assert ref2.path.exists()
    assert ref3.path.exists()

    assert manager.peek(ref1) is None, "should have evicted first image"
    assert manager.peek(ref2) is img2
    assert manager.peek(ref3) is img3

    # Resolving the first image should load it back into memory and should subsequently evict the second image.
    res1 = manager.resolve(ref1)
    assert res1.width == img1.width

    assert manager.peek(ref2) is None, "should have evicted second image"


def test_lifespan(tmp_path: Path):
    manager = Manager(root=tmp_path, max_in_memory=10)

    with lifespan(manager):
        ref1 = manager.save(canvas2d.ImageBitmap.create(1, 1))
        ref2 = manager.save(canvas2d.ImageBitmap.create(2, 2))
        ref3 = manager.save(canvas2d.ImageBitmap.create(3, 3))

    # After exiting the lifespan, there should be no images in memory.
    assert manager.peek(ref1) is None
    assert manager.peek(ref2) is None
    assert manager.peek(ref3) is None

    # And all images should still be on disk.
    assert ref1.path.exists()
    assert ref2.path.exists()
    assert ref3.path.exists()

    # Resolving an image should no longer be possible
    with pytest.raises(RuntimeError):
        manager.resolve(ref1)

    # Adding an image should no longer be possible
    with pytest.raises(RuntimeError):
        manager.save(canvas2d.ImageBitmap.create(4, 4))
