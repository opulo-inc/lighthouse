# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path

from ._prune import prune


def test_prune_non_existant(tmp_path: Path):
    non_existant_dir = tmp_path / "non_existant_dir"
    assert prune(parent=non_existant_dir, glob="*", retain=5) is None


def test_prune_empty(tmp_path: Path):
    assert prune(parent=tmp_path, glob="*", retain=5) == 0
    assert tmp_path.exists()


def test_prune_less_than_retain(tmp_path: Path):
    for i in range(3):
        (tmp_path / f"file_{i}").touch()
    assert prune(parent=tmp_path, glob="*", retain=5) == 0
    assert len(list(tmp_path.glob("*"))) == 3


def test_prune_normal(tmp_path: Path):
    for i in range(10):
        (tmp_path / f"file_{i}").touch()
    assert prune(parent=tmp_path, glob="*", retain=5) == 5

    names = sorted([p.name for p in tmp_path.glob("*")])

    assert names == ["file_5", "file_6", "file_7", "file_8", "file_9"]


def test_prune_keeps_unmatched(tmp_path: Path):
    for i in range(10):
        (tmp_path / f"file_{i}").touch()

    file_to_keep = tmp_path / "unmatched_file"

    file_to_keep.touch()

    assert prune(parent=tmp_path, glob="file_*", retain=0) == 10

    assert file_to_keep.exists()
