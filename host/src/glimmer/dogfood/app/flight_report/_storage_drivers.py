# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import shutil
import zipfile
from collections.abc import Generator
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Final, Protocol, override

import pydantic

from glimmer.common import logging
from glimmer.common.io_ext import SupportsRead, SupportsWrite
from glimmer.common.measure_time import MeasureTime

type FileSource = Path | str | bytes | pydantic.BaseModel


_log: Final[logging.Logger] = logging.named("reporter")


class IDriver(Protocol):
    def journal_writer(self) -> AbstractContextManager[SupportsWrite[bytes]]: ...
    def journal_reader(self) -> AbstractContextManager[SupportsRead[bytes]]: ...
    def add_file(self, src: Path, dest: Path, *, eager: bool = False): ...
    def add_file_contents(self, src: str | bytes, dest: Path): ...
    def finish(self): ...


@dataclass(kw_only=True, slots=True, repr=False)
class Memory(IDriver):
    """Collects report data in memory. Used solely for testing."""

    files: dict[str, FileSource] = field(default_factory=dict)
    journalio: BytesIO = field(default_factory=BytesIO, init=False)

    @override
    def finish(self):
        pass

    @override
    @contextmanager
    def journal_writer(self) -> Generator[SupportsWrite[bytes]]:
        yield self.journalio

    @override
    @contextmanager
    def journal_reader(self) -> Generator[SupportsRead[bytes]]:
        # This returns a read-only copy of the current journal contents. It's not efficient, as it's possible
        # that the journal could be large, but it's sufficient for testing purposes.
        yield BytesIO(self.journalio.getvalue())

    @override
    def add_file(self, src, dest, *, eager: bool = False):
        self.files[str(dest)] = src

    @override
    def add_file_contents(self, src: str | bytes, dest: Path):
        self.files[str(dest)] = src


@dataclass(kw_only=True, slots=True, repr=False)
class Directory(IDriver):
    """Collects report data into a directory on disk. Useful for testing, less useful on real hardware since it can
    lead to stressing out the SD card."""

    dest: Final[Path]

    pending_files: dict[Path, Path] = field(default_factory=dict, init=False)

    def __post_init__(self):
        self.dest.mkdir(parents=True, exist_ok=True)
        self._journal_path.touch()

    @property
    def _journal_path(self) -> Path:
        return self.dest / "journal.jsonseq"

    @override
    @contextmanager
    def journal_writer(self) -> Generator[SupportsWrite[bytes]]:
        with self._journal_path.open("ab") as fh:
            yield fh

    @override
    @contextmanager
    def journal_reader(self) -> Generator[SupportsRead[bytes]]:
        with self._journal_path.open("rb") as fh:
            yield fh

    @override
    def add_file(self, src, dest, *, eager=False):
        if eager:
            shutil.copyfile(src, self.dest / dest)
        else:
            self.pending_files[dest] = src

    @override
    def add_file_contents(self, src, dest):
        dest = self.dest / dest
        match src:
            case str() as content:
                dest.write_text(content)
            case _ as content:
                dest.write_bytes(content)

    @override
    def finish(self):
        for dst, src in self.pending_files.items():
            shutil.copyfile(src, self.dest / dst)

        self.pending_files.clear()


@dataclass(kw_only=True, slots=True, repr=False)
class Archive(IDriver):
    """Collects report data into a zip archive.

    More useful for actual hardware since it goes out of its way to avoid unnecessarily consuming disk space.
    """

    dest: Final[Path]

    archive: zipfile.ZipFile = field(init=False)
    pending_files: dict[Path, Path] = field(default_factory=dict, init=False)

    _workdir: TemporaryDirectory = field(init=False)
    _finished: bool = field(default=False, init=False)

    def __post_init__(self):
        if dest_parent := self.dest.parent:
            dest_parent.mkdir(parents=True, exist_ok=True)

        self.archive = zipfile.ZipFile(self.dest, mode="w", compression=zipfile.ZIP_STORED)

        # Create a temporary direcotry file for the journal, it'll be added to the archive during finish(). This is to
        # avoid having to keep replacing the journal in the archive every time a new entry is added, which would be
        # slow and wasteful.
        # Use a temporary directory since the journal file will not be kept open, it'll be appended to and closed.
        self._workdir = TemporaryDirectory(prefix="glimmer-reporter-")
        self._journal_path.touch()

    @property
    def _journal_path(self) -> Path:
        return Path(self._workdir.name) / "journal.jsonseq"

    @override
    @contextmanager
    def journal_writer(self) -> Generator[SupportsWrite[bytes]]:
        with self._journal_path.open("ab") as fh:
            yield fh

    @override
    @contextmanager
    def journal_reader(self) -> Generator[SupportsRead[bytes]]:
        if not self._finished:
            with self._journal_path.open("rb") as fh:
                yield fh
        # If the zip has been finalized, we need to read the journal from the archive instead of the workdir since the
        # workdir will have been deleted.
        else:
            with zipfile.ZipFile(self.dest, mode="r") as archive, archive.open("journal.jsonseq", mode="r") as fh:
                yield fh

    @override
    def add_file(self, src, dest, *, eager=False):
        if isinstance(dest, str):
            dest = Path(dest)

        if eager:
            # Write the file to the archive immediately.
            self._add_file(src, dest)
        else:
            # Just remember the original path so it can be added during finish(). This avoids using
            # more disk space until we actually need to create the archive, but requires that the file remain
            # unchanged until finish() is called.
            self.pending_files[dest] = src

            _log.debug(f"added '{src}' to pending files as '{dest}'")

    def _add_file(self, src: Path, dest: Path):
        compression = _compression_for_file_source(src)

        self.archive.write(
            src,
            arcname=str(dest),
            compress_type=compression,
        )

        _log.debug(f"added file '{src}' to archive as '{dest}'", size=src.stat().st_size, compress_type=compression)

    @override
    def add_file_contents(self, src, dest):
        match src:
            case str() as content:
                compress_type = zipfile.ZIP_LZMA
            case _ as content:
                compress_type = zipfile.ZIP_STORED

        self.archive.writestr(
            str(dest),
            data=content,
            compress_type=compress_type,
        )

        _log.debug(f"added binary data as '{dest}' to archive", size=len(content), compress_type=compress_type)

    @override
    def finish(self):
        _log.info("finalizing archive...")

        self._finished = True

        with MeasureTime() as timer, self.archive:
            with self._workdir:
                self._add_file(self._journal_path, Path("journal.jsonseq"))

            for dst, src in self.pending_files.items():
                self._add_file(src, dst)

        self.pending_files.clear()

        final_size = self.dest.stat().st_size

        _log.success(f"archive finalized at '{self.dest}', took {timer.elapsed:0.2f} seconds", size=final_size)


def _compression_for_file_source(src: FileSource) -> int:
    match src:
        case Path() as path:
            # Use the path extension as a hint. Really we're trying to avoid trying to compress non-compressable or
            # already compressesd data.
            match path.suffix.lower():
                # Known compressable text formats
                case ".json" | ".jsonld" | ".xml" | ".toml" | ".txt" | ".csv" | ".pos" | ".yaml" | ".md":
                    return zipfile.ZIP_LZMA

                # Know incompressable binary formats
                case "webp" | ".jpg" | ".jpeg" | ".png" | ".gif" | ".zip" | ".gz" | ".bz2" | ".xz" | ".zst" | ".7z":
                    return zipfile.ZIP_STORED

                case _:
                    # Err on the safe side and don't compress. This is largely just because we're so limited on CPU
                    # resources.
                    return zipfile.ZIP_STORED
        case str():
            # Assume str is text and compressable
            return zipfile.ZIP_LZMA
        case bytes() | _:
            # Assume bytes are binary and not compressable
            return zipfile.ZIP_STORED
