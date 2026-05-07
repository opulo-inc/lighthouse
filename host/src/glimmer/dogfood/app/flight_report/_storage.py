# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, Literal

import pydantic

from glimmer.common import json_seq, logging
from glimmer.common.dataclasses_ext import DataclassInstance

from . import _storage_drivers

type Destination = Path | Literal["<memory>"]
type FileSource = Path | str | bytes | pydantic.BaseModel | DataclassInstance

_log: Final[logging.Logger] = logging.named("flight_reporter")


# TODO: This is generic enough to be reused for other types of reports, not just flight reports. If we add preflight
# reports, this should be pulled into a common package.


@dataclass(slots=True)
class Storage:
    """Storage manages the persistent storage of report data, including the journal and any collected files.

    Depending on the destination, this will store data either in memory, on disk, or in a zip archive. Entries and
    files can be added until `finish()` is called, at which point, any necessary finalization steps will happen (like
    copying files into the archive, etc).
    """

    destination: Final[Destination]
    driver: _storage_drivers.IDriver = field(init=False, repr=False)

    _closed: bool = field(default=False, init=False, repr=False)

    def __post_init__(self):
        match self.destination:
            case "<memory>":
                self.driver = _storage_drivers.Memory()
            case Path() as path:
                if path.suffix.lower() == ".zip":
                    self.driver = _storage_drivers.Archive(dest=path)
                else:
                    self.driver = _storage_drivers.Directory(dest=path)
            case _:
                msg = f"invalid destination: {self.dest!r}"
                raise ValueError(msg)

        _log.info(f"collecting report data in '{self.destination!s}'")

    def _check_closed(self):
        if self._closed:
            msg = "cannot add to closed storage"
            raise RuntimeError(msg)

    def add_entry(self, entry: pydantic.BaseModel) -> None:
        """Appends an entry to the journal.

        Entry must be a `pydantic.BaseModel`.
        """
        self._check_closed()

        with self.driver.journal_writer() as journal:
            json_seq.append(
                journal,
                entry.model_dump_json(
                    # NOTE: this must be false to include auto-assigned ULIDs.
                    exclude_unset=False,
                    # NOTE: this must be false to include type discriminators for the union types.
                    exclude_defaults=False,
                    exclude_none=True,
                    warnings="warn",
                ),
            )

    def readback_entries[T](self, entry_type: type[T]) -> Iterable[T]:
        # Note there's no way to correctly type this as a generic function with special forms (Union, Annotated, etc.),
        # so this is limited to top-level pydantic models. This means the top-level journal items can't be discriminated
        # unions.
        """Reads all entries back from the journal file, using the given entry type to parse the JSON data.

        NOTE: This is *not* yet intended to be used in production code, it's just enough to work for tests. If we want
        to use this to read back large files to view reports, this should probably be done in a streaming/incremental
        fashion rather than reading everything into memory at once.
        """
        adapter = pydantic.TypeAdapter(entry_type)

        with self.driver.journal_reader() as journal:
            for seq in json_seq.read(journal):
                print(seq)
                yield adapter.validate_json(seq)

    def add_file(self, src: FileSource, dest: Path | str, *, eager: bool = False):
        """Adds a file or file content.

        `src` can be one of:
        - `Path` a path to an extant file on disk.
        - `str` a string representing the file content.
        - `bytes` a bytes object representing the file content.

        `dest` is the name of the file in the report's archive.

        The file is not necessarily immediately copied into the storage, so care should be taken if a file can change
        or get deleted after being added. If that's the case, pass `eager` to force the file to be immediately copied.
        """

        self._check_closed()

        if isinstance(dest, str):
            dest = Path(dest)

        match src:
            case Path() as path:
                self.driver.add_file(path, dest, eager=eager)
            case pydantic.BaseModel() as model:
                self.driver.add_file_contents(model.model_dump_json(), dest)
            case DataclassInstance() as instance:
                adapter = pydantic.TypeAdapter(type(instance))
                self.driver.add_file_contents(adapter.dump_json(instance), dest)
            case _ as content:
                self.driver.add_file_contents(content, dest)

    def finish(self):
        if self._closed:
            return

        self._closed = True

        _log.info("finalizing report...")

        self.driver.finish()

        _log.success(f"report data collected to '{self.destination!s}'")
