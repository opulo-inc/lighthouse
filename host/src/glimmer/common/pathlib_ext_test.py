# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from pathlib import Path

import pytest

from .pathlib_ext import safe_join, sanitize_filename, sanitize_path_name


@pytest.mark.parametrize(
    (
        "value",
        "expected",
    ),
    [
        ("Hello, World! .MP3", "hello-world.mp3"),
        ("spam & eggs", "spam-eggs"),
        (" multiple---dash and  space ", "multiple-dash-and-space"),
        ("\t whitespace-in-value \n", "whitespace-in-value"),
        ("underscore_in-value", "underscore_in-value"),
        ("__strip__underscore-value___.jpeg", "strip__underscore-value.jpeg"),
        ("--strip-dash-value---.png", "strip-dash-value.png"),
        ("__strip-mixed-value---.orange", "strip-mixed-value.orange"),
        ("_ -strip-mixed-value _-.bat", "strip-mixed-value.bat"),
        ("foo ıç bar.thing", "foo-c-bar.thing"),
        ("İstanbul.c", "istanbul.c"),
        ("multiple.extensions.TxT!", "multiple.extensions.txt"),
    ],
)
def test_sanitize_filename(value, expected):
    assert sanitize_filename(value) == expected


def test_sanitize_filename_max_len():
    assert sanitize_filename("longcatisloooooooooooooooooo.ng", max_len=14) == "longcatislo.ng"


def test_sanitize_path_name():
    assert sanitize_path_name("/oh/my/longcatisloooooooooooooooooo.ng", max_len=14) == Path("/oh/my/longcatislo.ng")


@pytest.mark.parametrize(
    ("root", "child", "result"),
    [
        ("/foo/bar", "baz", "/foo/bar/baz"),
        ("/foo/bar", "./baz", "/foo/bar/baz"),
        ("/foo/bar/", "baz", "/foo/bar/baz"),
        ("/foo/bar", "baz/boo", "/foo/bar/baz/boo"),
        ("/foo/bar", "./baz/boo", "/foo/bar/baz/boo"),
    ],
)
def test_safe_join(root: str, child: str, result: str):
    assert safe_join(root, child) == Path(result)


@pytest.mark.parametrize(
    ("root", "child", "match"),
    [
        ("/foo/bar", "../baz", "traversal"),
        ("/foo/bar", "/baz", "traversal"),
        ("/foo/bar", "../../baz", "traversal"),
        ("/foo/bar", ".", "parent"),
        ("/foo/bar", "", "parent"),
        ("/foo/bar", "../bar", "parent"),
    ],
)
def test_safe_join_fail(root: str, child: str, match: str):
    with pytest.raises(ValueError, match=match):
        safe_join(root, child)
