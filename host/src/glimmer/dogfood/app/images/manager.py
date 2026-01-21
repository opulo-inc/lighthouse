# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Image manager is used to handle moving captured and generated images between memory and disk as needed.

This is necessary since we're running on rather resource constrained hardware (Raspberry Pi) that has limited RAM and
usually no swap. As images can accumulate throughout the lifetime of the application, we can't just hold them in RAM
indefinitely. Manager handles moves older images to disk, and only loads them back into RAM when actually needed.
"""

from __future__ import annotations

import threading
import warnings
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import override
from weakref import WeakSet

from ulid import ULID

from glimmer.common import canvas2d
from glimmer.common.itertools_ext import first
from glimmer.dogfood.common.lifespan import SupportsLifespan


@dataclass(slots=True, kw_only=True)
class Manager(SupportsLifespan):
    root: Path
    max_in_memory: int = 10

    is_closed: bool = field(init=False, default=False)
    _in_memory: dict[ULID, InMemoryImage] = field(init=False, repr=False, default_factory=dict)
    _on_disk: dict[ULID, OnDiskImage] = field(init=False, repr=False, default_factory=dict)
    _referenced_images: WeakSet[canvas2d.IImageBitmap] = field(init=False, repr=False, default_factory=WeakSet)

    _lock: threading.Lock = field(init=False, repr=False, default_factory=threading.Lock)

    @property
    def is_over_capacity(self) -> bool:
        return len(self._in_memory) > self.max_in_memory

    @property
    def images(self) -> Iterable[InMemoryImage | OnDiskImage]:
        """Returns all images managed by this manager, both in memory and on disk."""
        yield from self._in_memory.values()
        yield from self._on_disk.values()

    @override
    def lifespan(self):
        self.ensure_root()
        try:
            yield self
        finally:
            self.close()
            self.save_all()
            self._report_leaks()

    def close(self):
        self.is_closed = True

    def _report_leaks(self):
        leaked = len(self._referenced_images)
        if not leaked:
            return

        warnings.warn(
            f"At least {leaked} images are still referenced in memory",
            UserWarning,
            stacklevel=2,
        )

    def ensure_root(self):
        if not self.root.exists():
            self.root.mkdir(parents=True, exist_ok=True)
        if not self.root.is_dir():
            msg = f"Root path '{self.root}' is not a directory"
            raise ValueError(msg)

    def add(self, image: canvas2d.IImageBitmap | canvas2d.SupportsToImage) -> ImageRef:
        if self.is_closed:
            msg = "Cannot add image to closed manager"
            raise RuntimeError(msg)

        if isinstance(image, canvas2d.SupportsToImage):
            image = image.to_image()

        ulid = ULID()
        in_memory = InMemoryImage(ulid=ulid, image=image)
        self._in_memory[ulid] = in_memory

        with self._lock:
            self._evict_locked()

        return ImageRef(ulid=ulid)

    def get(self, ref: ImageRef | ULID | str) -> InMemoryImage | OnDiskImage:
        """Gets the image as-is from either memory or disk, without loading it into memory if it's on disk.

        This is non-blocking.

        """
        match ref:
            case ImageRef(ulid=ulid):
                pass
            case ULID() as ulid:
                pass
            case str() as val:
                ulid = ULID.from_str(val)

        if image := self._in_memory.get(ulid):
            return image

        if image := self._on_disk.get(ulid):
            return image

        msg = f"Image {ulid} not found"
        raise KeyError(msg)

    def resolve(self, ref: ImageRef | ULID | str) -> InMemoryImage:
        image = self.get(ref)

        if isinstance(image, InMemoryImage):
            return image

        with self._lock:
            image = self._unevict_locked(image.ulid)

        return image

    def save_all(self):
        """Saves all in-memory images to disk."""
        with self._lock:
            for in_memory in list(self._in_memory.values()):
                self._save_one(in_memory)

    def _save_one(self, in_memory: InMemoryImage) -> OnDiskImage:
        if on_disk := self._on_disk.get(in_memory.ulid):
            return on_disk

        on_disk_path = self.root / f"{in_memory.ulid}.png"

        if not on_disk_path.exists():
            in_memory.image.save(on_disk_path)

        on_disk = OnDiskImage(ulid=in_memory.ulid, path=on_disk_path)

        self._on_disk[on_disk.ulid] = on_disk

        # NOTE: We don't remove the in-memory image reference until after saving to disk for two reasons:
        # 1. To avoid losing the image if saving to disk fails
        # 2. To allow `get()` to be non-blocking, as the image will definitely be in one of the two stores until
        #    after this next line.
        self._in_memory.pop(in_memory.ulid)

        self._referenced_images.add(in_memory.image)

        del in_memory

        return on_disk

    def _load_one(self, on_disk: OnDiskImage) -> InMemoryImage:
        # This shouldn't usually happen, but just in case
        if in_memory := self._in_memory.get(on_disk.ulid):
            return in_memory

        image = canvas2d.ImageBitmap.load(on_disk.path)

        in_memory = InMemoryImage(
            ulid=on_disk.ulid,
            image=image,
            path=on_disk.path,
        )

        self._in_memory[in_memory.ulid] = in_memory

        # NOTE: Unlike _save_one, we do not remove the on-disk image or its record, as this allows us to re-evict it
        # without needing to encode and write it again, and ensures that any existing `OnDiskImage` instances remain
        # valid.

        return in_memory

    def _evict_locked(self):
        # Moves the oldest image to disk if we're over the limit
        if not self.is_over_capacity:
            return None

        oldest_ulid = first(self._in_memory)
        oldest_image = self._in_memory[oldest_ulid]

        on_disk = self._save_one(oldest_image)

        # TODO: Figure out a way to destory the in-memory image to immediately free up RAM without waiting for GC?
        # Or maybe keep track of weakrefs to report if something is holding onto it for a long time?

        return on_disk

    def _unevict_locked(self, ulid: ULID) -> InMemoryImage:
        # Loads an image back into RAM.
        on_disk = self._on_disk[ulid]
        in_memory = self._load_one(on_disk)

        # Evict another image if necessary.
        self._evict_locked()

        return in_memory


@dataclass
class InMemoryImage:
    ulid: ULID
    image: canvas2d.IImageBitmap

    path: Path | None = None
    """The path to the on-disk image, if it has been written to disk."""


@dataclass
class OnDiskImage:
    ulid: ULID
    path: Path


@dataclass
class ImageRef:
    ulid: ULID
