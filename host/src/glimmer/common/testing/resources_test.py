# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from . import resources


def test_path_no_arg():
    assert resources.path().exists()
    assert resources.path().is_dir()


def test_path():
    assert resources.path("example-resource.txt").exists()


def test_read_text():
    assert resources.read_text("example-resource.txt") == "Hello\n"


def test_read_bytes():
    assert resources.read_bytes("example-resource.txt") == b"Hello\n"
