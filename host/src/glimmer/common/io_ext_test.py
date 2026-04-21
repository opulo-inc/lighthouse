# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from io import BytesIO, StringIO

from .io_ext import create_reader, create_writer

TEST_STRING = "Hello, World!"


def test_create_from_path(tmp_path):
    path = tmp_path / "test.txt"

    with create_writer(path, mode="w") as writer:
        writer.write(TEST_STRING)

    with create_reader(path, mode="r") as reader:
        content = reader.read()
        assert content == TEST_STRING


def test_create_from_stringio():
    with create_writer(StringIO(), mode="w") as writer:
        writer.write(TEST_STRING)

    with create_reader(StringIO(TEST_STRING), mode="r") as reader:
        content = reader.read()
        assert content == TEST_STRING


def test_create_from_bytesio():
    data = TEST_STRING.encode("utf-8")

    with create_writer(BytesIO(), mode="wb") as writer:
        writer.write(data)

    with create_reader(BytesIO(data), mode="rb") as reader:
        content = reader.read()
        assert content == data


def test_create_from_reader_writer():
    with create_writer(StringIO(), mode="w") as writer:  # noqa: SIM117
        with create_writer(writer, mode="w") as nested_writer:
            assert nested_writer is writer, "should yield the same writer instance"

    with create_reader(StringIO(TEST_STRING), mode="r") as reader:  # noqa: SIM117
        with create_reader(reader, mode="r") as nested_reader:
            assert nested_reader is reader, "should yield the same reader instance"
