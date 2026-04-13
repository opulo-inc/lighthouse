# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import zipfile
from pathlib import Path

from pydantic import BaseModel

from ._storage import Storage
from ._storage_drivers import Archive, Directory, Memory


class Entry(BaseModel):
    num: int
    value: str


def test_memory():
    storage = Storage(destination="<memory>")
    driver = storage.driver
    assert isinstance(driver, Memory)

    storage.add_entry(Entry(num=1, value="one"))
    storage.add_entry(Entry(num=2, value="two"))
    storage.add_file(b"file contents", dest="file.txt")

    storage.finish()

    entries = list(storage.readback_entries(Entry))
    assert entries == [Entry(num=1, value="one"), Entry(num=2, value="two")]

    assert driver.files["file.txt"] == b"file contents"


def test_directory(tmp_path: Path):
    dest = tmp_path / "report"
    storage = Storage(destination=dest)
    driver = storage.driver
    assert isinstance(driver, Directory)

    storage.add_entry(Entry(num=1, value="one"))
    storage.add_entry(Entry(num=2, value="two"))
    storage.add_file(b"file contents", dest="file.txt")

    # add an existing file, first eagerly, then non-eagerly
    existing = tmp_path / "existing.txt"
    existing.write_text("existing contents")

    storage.add_file(existing, dest="existing_eager.txt", eager=True)
    assert (dest / "existing_eager.txt").exists(), "eagerly added file should be copied immediately"

    storage.add_file(existing, dest="existing_lazy.txt", eager=False)
    assert not (dest / "existing_lazy.txt").exists(), (
        "non-eagerly added file should not be copied until finish() is called"
    )

    storage.finish()

    assert (dest / "journal.jsonseq").exists(), "should have created the journal file"
    assert (dest / "existing_lazy.txt").exists(), "non-eagerly added file should be copied during finish()"

    entries = list(storage.readback_entries(Entry))
    assert entries == [Entry(num=1, value="one"), Entry(num=2, value="two")]


def test_archive(tmp_path: Path):
    dest = tmp_path / "report.zip"
    storage = Storage(destination=dest)
    driver = storage.driver
    assert isinstance(driver, Archive)

    storage.add_entry(Entry(num=1, value="one"))
    storage.add_entry(Entry(num=2, value="two"))
    storage.add_file(b"file contents", dest="file.txt")

    storage.finish()

    with zipfile.ZipFile(dest, mode="r") as archive:
        assert "journal.jsonseq" in archive.namelist(), "should have created the journal file in the archive"
        assert "file.txt" in archive.namelist(), "added file should be in the archive"

        with archive.open("file.txt") as f:
            contents = f.read()
            assert contents == b"file contents", "file contents should be preserved in the archive"

    entries = list(storage.readback_entries(Entry))
    assert entries == [Entry(num=1, value="one"), Entry(num=2, value="two")]
