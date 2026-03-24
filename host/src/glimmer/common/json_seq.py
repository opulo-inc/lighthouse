# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""Basic implementation of JavaScript Object Notation (JSON) Text Sequences (JSON-SEQ) (RFC 7464)

This provides a means of encoding and decoding multiple JSON texts into a single file, making it possible to produce or
consume JSON object in an incremental fashion. This is particularly useful for things like logs where producing records
naturally happens incrementally and in many cases it's useful to be able to read them incrementally as well.

A JSON text sequence consists of any number of JSON texts, all encoded in UTF-8, each prefixed by an ASCII Record
Separator (0x1E), and each ending with an ASCII Line Feed character (0x0A).

This implementation provides basic functions to read and write JSON sequences. It does not dictate or integrate with any
specific JSON parser or serializer, it produces and consumes each JSON text as a sequence of bytes. Technically, this
could be used for any text-based format (so long as it doesn't use 0x1E), but it is specifically designed with JSON in
mind.

References:
- https://datatracker.ietf.org/doc/html/rfc7464#section-2.4
- https://en.wikipedia.org/wiki/JSON_streaming
- https://www.ncbi.nlm.nih.gov/datasets/docs/v2/reference-docs/file-formats/metadata-files/why-jsonl/
- https://github.com/umarbutler/orjsonl
- https://github.com/sgillies/jsonseq
"""

from __future__ import annotations

from collections.abc import Generator, Iterable

from glimmer.common import io_ext

type JsonSeqSource = io_ext.ReaderSource[bytes]
type JsonSeqDestination = io_ext.WriterDestination[bytes]
type Sequence = bytes


def read(source: JsonSeqSource) -> Generator[Sequence]:
    """Reads sequences from the given source. The source can be a file path or a file-like object."""
    with io_ext.create_reader(source, mode="rb") as reader:
        yield from read_sequences(reader)


def append(destination: JsonSeqDestination, sequence: Sequence | str) -> None:
    """Appends a single sequence to the destination."""
    with io_ext.create_writer(destination, mode="ab") as writer:
        write_sequence(writer, sequence)


def extend(destination: JsonSeqDestination, sequences: Iterable[Sequence | str]) -> None:
    """Appends multiple sequences to the destination."""
    with io_ext.create_writer(destination, mode="ab") as writer:
        for sequence in sequences:
            write_sequence(writer, sequence)


def replace(destination: JsonSeqDestination, sequences: Iterable[Sequence]) -> None:
    """Replaces the content of the destination with the given sequences."""
    with io_ext.create_writer(destination, mode="wb") as writer:
        for sequence in sequences:
            write_sequence(writer, sequence)


def read_sequences(reader: io_ext.SupportsRead[bytes]) -> Generator[Sequence]:
    """Reads sequences from the given reader until end of file."""
    while True:
        sequence, is_eof = _read_until(reader, delimiter=b"\x1e")
        if sequence:
            yield sequence
        if is_eof:
            break


def write_sequence(writer: io_ext.SupportsWrite[bytes], sequence: Sequence | str) -> None:
    """Writes a single sequence to the writer, prefixed with the result separator delimiter."""
    if isinstance(sequence, str):
        sequence = sequence.encode("utf-8")

    writer.write(b"\x1e")
    writer.write(sequence)
    writer.write(b"\n")


def _read_until(
    reader: io_ext.SupportsRead[bytes],
    delimiter: bytes = b"\x1e",
) -> tuple[bytes, bool]:
    """Read sequences from a reader until the delimiter or end of file.

    Returns a tuple of the read bytes and a boolean indicating if the end of file was reached.
    The delimiter is not included in the output.
    """
    buffer = bytearray()

    while True:
        char = reader.read(1)
        if not char:
            return bytes(buffer), True
        if char == delimiter:
            return bytes(buffer), False

        buffer += char
