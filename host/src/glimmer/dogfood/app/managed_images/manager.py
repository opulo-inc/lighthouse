# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Image manager is used to handle moving captured and generated images between memory and disk as needed.

This is necessary since we're running on rather resource constrained hardware (Raspberry Pi) that has limited RAM and
usually no swap. As images can accumulate throughout the lifetime of the application, we can't just hold them in RAM
indefinitely. Manager proactively saves images to disk, and only keeps them in RAM when actually needed.
"""

from __future__ import annotations

import gc
import shutil
import threading
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import override
from weakref import WeakSet

from ulid import ULID

from glimmer.common import canvas2d, logging
from glimmer.common.canvas2d.helpers import to_image
from glimmer.common.itertools_ext import first
from glimmer.dogfood.common.lifespan import SupportsLifespan

from .ref import ImageOrRef, ImageRef
from .saver import ImageSaver


@dataclass(slots=True, kw_only=True)
class Manager(SupportsLifespan, ImageSaver):
    root: Path
    max_in_memory: int = 10
    report_leaks: bool = True

    is_closed: bool = field(init=False, default=False)
    _in_memory: dict[ULID, canvas2d.IImageBitmap] = field(init=False, repr=False, default_factory=dict)
    _saved: dict[ULID, ImageRef] = field(init=False, repr=False, default_factory=dict)
    _referenced_images: WeakSet[canvas2d.ImageLike] = field(init=False, repr=False, default_factory=WeakSet)

    _lock: threading.Lock = field(init=False, repr=False, default_factory=threading.Lock)
    _log: logging.Logger = field(init=False, repr=False, default_factory=lambda: logging.prefix("images"))

    @property
    def is_over_capacity(self) -> bool:
        return len(self._in_memory) > self.max_in_memory

    @property
    def images(self) -> Iterable[ImageRef]:
        """Returns all images managed by this manager."""
        yield from self._saved.values()

    @property
    def images_in_memory(self) -> Sequence[ImageRef]:
        """Returns a snapshot of the images currently held in memory.
        Note: this is non-blocking and may be stale before returning if eviction happens. Use only for logging / metrics.
        """
        keys = list(self._in_memory.keys())
        return [self._saved[ulid] for ulid in keys]

    def clean_all(self):
        """Deletes all images in the disk storage location, even those from previous runs. Use with caution."""
        self._log.warn("removing all images from disk", root=self.root)
        if not self.root.exists():
            return
        shutil.rmtree(self.root)
        self._ensure_root()

    @override
    def lifespan(self):
        self._ensure_root()
        try:
            yield self
        finally:
            self.close()
            self._report_leaks()

    def close(self):
        with self._lock:
            self.is_closed = True
            self._in_memory.clear()

    def _ensure_root(self):
        if not self.root.exists():
            self.root.mkdir(parents=True, exist_ok=True)
        if not self.root.is_dir():
            msg = f"Root path '{self.root}' is not a directory"
            raise RuntimeError(msg)

    def _report_leaks(self):
        # TODO: I'm not sure how effective this actual is in practice, as I'm not sure how many false positives
        # / negatives it will report.
        if not self.report_leaks:
            return

        gc.collect()

        leaked = len(self._referenced_images)
        if not leaked:
            return

        referrers = [f"{type(ref)!r} @ {id(ref):#02x}" for ref in gc.get_referrers(self._referenced_images)]

        self._log.warn(f"At least {leaked} images are still referenced in memory", referrers=referrers)

    @override
    def save(self, image: ImageOrRef) -> ImageRef:
        """Saves an image and adds it to the manager.

        The image will be saved to disk, and may no longer be directly accessible in memory. Use `Manager.resolve()`
        to get the bitmap back into memory.

        Adding an image will also trigger eviction of older images if the in-memory limit is exceeded.

        NOTE: This method is blocking, as it does file I/O and may lock for a short time while evicting images.
        """
        if self.is_closed:
            msg = "Cannot add image to closed manager"
            raise RuntimeError(msg)

        if isinstance(image, ImageRef):
            return image

        self._referenced_images.add(image)

        reified_image = to_image(image)

        ulid = ULID()

        ref = self._save_one(ulid, reified_image)

        with self._lock:
            self._in_memory[ulid] = reified_image
            self._evict_locked()

        return ref

    def by_ulid(self, ref: ImageRef | ULID | str) -> ImageRef:
        """Returns an ImageRef by its ULID.

        Note: This method is non-blocking.
        """
        match ref:
            case ImageRef():
                return ref
            case ULID() as ulid:
                pass
            case str() as val:
                ulid = ULID.from_str(val)

        return self._saved[ulid]

    def peek(self, ref: ImageRef | ULID | str) -> canvas2d.IImageBitmap | None:
        """Returns the image in memory if it is currently loaded, or None it's not.

        Note: This method is non-blocking.
        """
        ref = self.by_ulid(ref)
        return self._in_memory.get(ref.ulid)

    def resolve(self, ref: ImageRef | ULID | str) -> canvas2d.IImageBitmap:
        """Given an image ref, returns the image in memory, loading it from disk if necessary.

        Note: this method will block if the image needs to be loaded from disk.
        """
        ref = self.by_ulid(ref)

        if (image := self._in_memory.get(ref.ulid)) is not None:
            return image

        if self.is_closed:
            msg = "Cannot resolve image from closed manager"
            raise RuntimeError(msg)

        with self._lock:
            return self._unevict_locked(ref)

    def _save_one(self, ulid: ULID, image: canvas2d.IImageBitmap) -> ImageRef:
        on_disk_path = self.root / f"{ulid!s}.png"

        image.save(on_disk_path)

        self._log.debug("saved image to disk", path=on_disk_path)

        ref = ImageRef(
            ulid=ulid,
            path=on_disk_path,
        )

        self._saved[ref.ulid] = ref

        return ref

    def _load_one(self, ref: ImageRef) -> canvas2d.IImageBitmap:
        # This shouldn't usually happen, but just in case
        if in_memory := self._in_memory.get(ref.ulid):
            return in_memory

        image = canvas2d.ImageBitmap.load(ref.path)
        self._in_memory[ref.ulid] = image

        return image

    def _evict_locked(self):
        # Removes the oldest images from memory until we're back under capacity.
        while self.is_over_capacity:
            oldest_ulid = first(self._in_memory)
            self._in_memory.pop(oldest_ulid)
            # TODO: Figure out a way to destory the in-memory image to immediately free up RAM without waiting for GC?
            # Or maybe keep track of weakrefs to report if something is holding onto it for a long time?

    def _unevict_locked(self, ref: ImageRef) -> canvas2d.IImageBitmap:
        # Loads an image back into RAM.
        in_memory = self._load_one(ref)

        # Evict images if needed
        self._evict_locked()

        return in_memory
