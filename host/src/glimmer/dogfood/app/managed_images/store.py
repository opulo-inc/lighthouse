# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Image store that saves images to disk and keeps a handful in memory.

This is necessary since we're running on rather resource constrained hardware (Raspberry Pi) that has limited RAM and
usually no swap. As images can accumulate throughout the lifetime of the application, we can't just hold them in RAM
indefinitely. This proactively saves images to disk, and only keeps them in RAM when actually needed.
"""

from __future__ import annotations

import shutil
import threading
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, override

from ulid import ULID

from glimmer.common import canvas2d, logging
from glimmer.common.canvas2d.helpers import to_image
from glimmer.common.itertools_ext import first
from glimmer.common.lifespan import SupportsLifespan

from .model import Image, ImageOrRef, ImageRef, ImageRefLike, IReader, IWriter


@dataclass(slots=True, kw_only=True)
class Store(SupportsLifespan, IReader, IWriter):
    root_path: Final[Path]

    max_in_memory: int = 10

    is_closed: bool = field(init=False, default=False)

    _in_memory: dict[ULID, Image] = field(init=False, repr=False, default_factory=dict)
    _images: dict[ULID, ImageRef] = field(init=False, repr=False, default_factory=dict)

    _lock: threading.Lock = field(init=False, repr=False, default_factory=threading.Lock)
    _log: logging.Logger = field(init=False, repr=False, default_factory=lambda: logging.named("managed_images.store"))

    @property
    def is_over_capacity(self) -> bool:
        return len(self._in_memory) > self.max_in_memory

    @override
    def lifespan(self):
        # TODO: Temporarily removing all old images at startup until reporting is set up.
        self.clean_all()
        self._ensure_root()

        try:
            yield self
        finally:
            self.close()

    def close(self):
        with self._lock:
            self.is_closed = True
            self._in_memory.clear()

    def _check_closed(self, operation: str):
        if self.is_closed:
            msg = f"Store closed, can not call {operation}"
            raise RuntimeError(msg)

    def _ensure_root(self):
        if not self.root_path.exists():
            self.root_path.mkdir(parents=True, exist_ok=True)
        if not self.root_path.is_dir():
            msg = f"Root path '{self.root_path}' is not a directory"
            raise RuntimeError(msg)

    def clean_all(self):
        """Deletes all images in the disk storage location, even those from previous runs. Use with caution."""
        self._log.warn(f"removing all images from `{self.root_path}`")
        if not self.root_path.exists():
            return
        shutil.rmtree(self.root_path)
        self._ensure_root()

    @override
    def list(self) -> Sequence[ImageRef]:
        return list(self._images.values())

    def list_cached(self) -> Sequence[ImageRef]:
        """Returns a list of all image refs that are currently cached in memory."""
        return [self._images[ulid] for ulid in self._in_memory]

    @override
    def ref(self, ref: ImageRefLike) -> ImageRef:
        match ref:
            case ImageRef():
                return ref
            case ULID() as ulid:
                return self._images[ulid]
            case str() as s:
                ulid = ULID.from_str(s)
                return self._images[ulid]

    @override
    def get(self, ref: ImageRefLike) -> Image:
        """Loads an image into memory.

        If the image is already in memory, this is a no-op. Otherwise, the image will be loaded from disk. If the
        in-memory cache is full, this may trigger eviction of other images from memory. This is blocking.
        """
        self._check_closed("get_image")

        with self._lock:
            ref = self.ref(ref)

            if in_memory := self._in_memory.get(ref.ulid):
                return in_memory

        # Release lock while loading image.

        image = canvas2d.ImageBitmap.load(ref.path)

        with self._lock:
            self._in_memory[ref.ulid] = image
            # evict if over capacity after loading this one
            self._evict_locked()

        return image

    @override
    def peek(self, ref: ImageRefLike) -> Image | None:
        """Returns the image in memory if it is currently loaded, or None it's not.

        Note: This method is non-blocking.
        """
        with self._lock:
            ref = self.ref(ref)
            return self._in_memory.get(ref.ulid)

    @override
    def save(self, image: ImageOrRef) -> ImageRef:
        """Saves an image to disk.

        The image will be saved to disk, and depending on cache eviction, may no longer be directly accessible in
        memory. Use `load` to get the image back into memory.

        Adding an image will also trigger eviction of older images if the in-memory limit is exceeded.

        Note: This blocks until the image is written to disk. In the future, it might make sense to make use of a
              `background.Scheduler`, but typically image generation is already happening within a blocking operation
              (like capturing an image and running machine vision), so it's not imperative at the moment.
        """
        self._check_closed("save_image")

        if isinstance(image, ImageRef):
            return image

        reified_image = to_image(image)

        ulid = ULID()
        ref = ImageRef(ulid=ulid, path=self.root_path / f"{ulid!s}.png")

        reified_image.save(ref.path)

        self._log.debug("saved image to disk", path=ref.path)

        with self._lock:
            self._in_memory[ulid] = reified_image
            self._images[ulid] = ref
            self._evict_locked()

        return ref

    def _evict_locked(self):
        # Removes the oldest images from memory until we're back under capacity.
        while self.is_over_capacity:
            oldest_ulid = first(self._in_memory)
            self._in_memory.pop(oldest_ulid)
