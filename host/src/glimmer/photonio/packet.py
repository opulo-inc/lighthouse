# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import dataclasses
from struct import Struct
from typing import ClassVar

__all__ = ["Packet", "Struct"]


class Packet:
    """
    Base class for serialization to/from bytes using Python's struct module.

    Subclasses should be dataclasses and should pass `packet_format` as a metaclass argument, for example:

    ```py
        @dataclass
        class Command(Packet, packet_format="BB"):
            id: int
            value: int
    ```
    """

    packet_format: ClassVar[str] = ""
    packet_struct: ClassVar[Struct] = Struct("")
    packet_size: ClassVar[int] = 0

    def __init_subclass__(cls, *, packet_format: str | None = None, **kwargs):
        super().__init_subclass__(**kwargs)
        if packet_format is None:
            return

        if packet_format.startswith("+"):
            parent = cls.mro()[0]
            parent_format: str | None = getattr(parent, "packet_format", None)
            if parent_format is None:
                msg = "{cls!r} base class {parent!r} must have packet_format defined in order to use the `+` specifier."
                raise TypeError(msg)

            packet_format = parent_format + packet_format[1:]

        cls.packet_format = packet_format
        cls.packet_struct = Struct(packet_format)
        cls.packet_size = cls.packet_struct.size

    def pack(self) -> bytes:
        names = [field.name for field in dataclasses.fields(self)]  # type: ignore
        values = [getattr(self, name) for name in names]
        return self.packet_struct.pack(*values)

    @classmethod
    def unpack(cls, data: bytes, *, strict_len: bool = False):
        # Remove trailing extra bytes to allow for decoding things like the
        # packet header from a longer packet.
        size = cls.packet_size

        if len(data) > size:
            if not strict_len:
                data = data[:size]
            else:
                msg = "expected {size} bytes, got {len(data)}"
                raise ValueError(msg)

        values = cls.packet_struct.unpack(data)
        names = [field.name for field in dataclasses.fields(cls)]  # type: ignore
        kwargs = dict(zip(names, values, strict=True))

        return cls(**kwargs)
