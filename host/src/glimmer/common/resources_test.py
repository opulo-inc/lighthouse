# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from . import resources


def test_path():
    assert resources.path("testing/resources/example-resource.txt").exists()
    assert resources.path("/testing/resources/example-resource.txt").exists(), "should work even with leading slash"


def test_read_text():
    assert resources.read_text("testing/resources/example-resource.txt") == "Hello\n"


def test_read_bytes():
    assert resources.read_bytes("testing/resources/example-resource.txt") == b"Hello\n"
