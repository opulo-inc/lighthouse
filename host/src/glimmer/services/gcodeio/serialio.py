# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Utilities for working with PySerial."""

from io import TextIOBase, UnsupportedOperation


class AbstractSerialTextIO(TextIOBase):
    @property
    def name(self) -> str:
        raise NotImplementedError

    def writeline(self, data: str) -> int:
        raise UnsupportedOperation()

    def cancel_read(self) -> None:
        raise UnsupportedOperation()

    @property
    def read_timeout(self) -> float | None:
        raise NotImplementedError

    @property
    def write_timeout(self) -> float | None:
        raise NotImplementedError
