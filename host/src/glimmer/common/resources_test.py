# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from pathlib import Path

from . import resources


def test_resolve_anchor_infer():
    assert resources.resolve_anchor() == Path(__file__).parent, "should resolve to the current file's directory"


def test_path():
    assert resources.path("testing/resources/example-resource.txt").exists()
    assert resources.path("/testing/resources/example-resource.txt").exists(), "should work even with leading slash"


def test_package_root():
    root = resources.package_root()
    assert root.exists(), "package root should exist"
    assert root.is_absolute, "package root should be an absolute path"


def test_ancestor_paths():
    ancestors = resources.ancestor_paths()
    assert len(ancestors) > 0, "should find at least one ancestor path"
    assert all(p.exists() for p in ancestors), "all ancestor paths should exist"
    assert all(p.is_absolute() for p in ancestors), "all ancestor paths should be absolute"
    assert all(p.is_dir() for p in ancestors), "all ancestor paths should be directories"
    assert ancestors[-1] == resources.package_root(), "last ancestor path should be the package root"


def test_read_text():
    assert resources.read_text("testing/resources/example-resource.txt") == "Hello\n"


def test_read_bytes():
    assert resources.read_bytes("testing/resources/example-resource.txt") == b"Hello\n"
