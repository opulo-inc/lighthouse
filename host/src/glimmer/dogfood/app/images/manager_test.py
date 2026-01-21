# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from pathlib import Path

from glimmer.common import canvas2d
from glimmer.dogfood.common.lifespan import lifespan

from .manager import InMemoryImage, Manager, OnDiskImage


def test_basics(tmp_path: Path):
    manager = Manager(root=tmp_path, max_in_memory=2)

    # Add images, the third one should evict the first to disk
    img1 = canvas2d.ImageBitmap.create(1, 1)
    ref1 = manager.add(img1)

    img2 = canvas2d.ImageBitmap.create(2, 2)
    ref2 = manager.add(img2)

    img3 = canvas2d.ImageBitmap.create(3, 3)
    ref3 = manager.add(img3)

    # Get images, the first one should be on disk, the rest should be in memory
    retrieved1 = manager.get(ref1)
    assert isinstance(retrieved1, OnDiskImage)

    retrieved2 = manager.get(ref2)
    assert isinstance(retrieved2, InMemoryImage)
    assert retrieved2.image.width == 2

    retrieved3 = manager.get(ref3)
    assert isinstance(retrieved3, InMemoryImage)
    assert retrieved3.image.width == 3

    # Resolving the first image should load it back into RAM and should subsequently evict the second image to disk
    resolved1 = manager.resolve(ref1)
    assert resolved1.image.width == 1
    assert resolved1.path is not None, "should have a path since it was persisted"
    assert resolved1.path.exists()

    # Now the second image should be on disk
    retrieved2 = manager.get(ref2)
    assert isinstance(retrieved2, OnDiskImage)


def test_lifespan(tmp_path: Path):
    manager = Manager(root=tmp_path, max_in_memory=10)

    with lifespan(manager):
        manager.add(canvas2d.ImageBitmap.create(1, 1))
        manager.add(canvas2d.ImageBitmap.create(2, 2))
        manager.add(canvas2d.ImageBitmap.create(3, 3))

    # After exiting the lifespan, all images should be saved to disk
    for image in manager.images:
        assert isinstance(image, OnDiskImage)
        assert image.path is not None
        assert image.path.exists()
