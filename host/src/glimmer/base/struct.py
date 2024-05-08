# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import abc
import dataclasses
from struct import Struct

__all__ = ["Packet", "Struct"]


class Packet(abc.ABC):
    """
    Base class for serialization to/from bytes using Python's struct module.

    Subclasses should be dataclasses and should override the class "FORMAT"
    property to define their format struct.
    """

    FORMAT: Struct = Struct("")

    def pack(self) -> bytes:
        names = [field.name for field in dataclasses.fields(self)]  # type: ignore
        values = [getattr(self, name) for name in names]
        return self.FORMAT.pack(*values)

    @classmethod
    def unpack(cls, data: bytes, *, strict_len: bool = False):
        # Remove trailing extra bytes to allow for decoding things like the
        # packet header from a longer packet.
        size = cls.FORMAT.size

        if len(data) > size:
            if not strict_len:
                data = data[:size]
            else:
                msg = "expected {size} bytes, got {len(data)}"
                raise ValueError(msg)

        values = cls.FORMAT.unpack(data)
        names = [field.name for field in dataclasses.fields(cls)]  # type: ignore
        kwargs = dict(zip(names, values, strict=True))

        return cls(**kwargs)
