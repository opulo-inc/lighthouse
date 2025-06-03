# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from io import BytesIO

from . import json_seq


def test_read_empty():
    src = BytesIO()
    sequences = json_seq.read(src)
    assert list(sequences) == []


def test_read_single_sequence():
    src = BytesIO(b'\x1e{"hello": "world"}')
    sequences = json_seq.read(src)
    assert list(sequences) == [b'{"hello": "world"}\n']


def test_read_multiple_sequences():
    src = BytesIO(b'\x1e{"hello": "world"}\x1e{"foo": "bar"}')
    sequences = json_seq.read(src)
    assert list(sequences) == [b'{"hello": "world"}', b'{"foo": "bar"}']


def test_read_blank_sequences():
    src = BytesIO(b'\x1e\x1e{"foo": "bar"}\n\x1e')
    sequences = json_seq.read(src)
    assert list(sequences) == [b'{"foo": "bar"}\n'], "should skip blank sequences"


def test_read_preserves_newlines():
    src = BytesIO(b'\x1e{"foo":\n "bar"}\n\x1e{"baz": "qux"}\n')
    sequences = json_seq.read(src)
    assert list(sequences) == [b'{"foo":\n "bar"}\n', b'{"baz": "qux"}\n'], "should preserve newlines in sequences"


def test_append():
    dst = BytesIO()
    json_seq.append(dst, b'{"hello": "world"}')
    assert dst.getvalue() == b'\x1e{"hello": "world"}\n'


def test_extend():
    dst = BytesIO()
    json_seq.extend(dst, [b'{"hello": "world"}', b'{"foo": "bar"}'])
    assert dst.getvalue() == b'\x1e{"hello": "world"}\n\x1e{"foo": "bar"}\n'
