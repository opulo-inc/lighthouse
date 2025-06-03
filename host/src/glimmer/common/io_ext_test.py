# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from io import BytesIO, StringIO

from .io_ext import append_bytes, append_text, write_bytes, write_text


def test_write_text(tmp_path):
    path = tmp_path / "test.txt"
    content = "Hello, World!"
    write_text(path, content)
    assert path.read_text() == content


def test_append_text(tmp_path):
    path = tmp_path / "test.txt"
    append_text(path, "Hello")
    assert path.read_text() == "Hello"
    append_text(path, ", World!")
    assert path.read_text() == "Hello, World!"


def test_append_text_stringio():
    buf = StringIO()
    append_text(buf, "Hello")
    assert buf.getvalue() == "Hello"
    append_text(buf, ", World!")
    assert buf.getvalue() == "Hello, World!"


def test_write_bytes(tmp_path):
    path = tmp_path / "test.txt"
    content = b"Hello, World!"
    write_bytes(path, content)
    assert path.read_bytes() == content


def test_append_bytes(tmp_path):
    path = tmp_path / "test.txt"
    append_bytes(path, b"Hello")
    assert path.read_bytes() == b"Hello"
    append_bytes(path, b", World!")
    assert path.read_bytes() == b"Hello, World!"


def test_append_bytes_bytesio():
    buf = BytesIO()
    append_bytes(buf, b"Hello")
    assert buf.getvalue() == b"Hello"
    append_bytes(buf, b", World!")
    assert buf.getvalue() == b"Hello, World!"
