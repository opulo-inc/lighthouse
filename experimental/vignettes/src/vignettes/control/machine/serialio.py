# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import serial


def open(  # noqa: A001
    port_name: str,
    /,
    *args,
    encoding="utf-8",
    newline="\n",
    read_timeout: float = 10,
    write_timeout: float = 10,
    **kwargs,
):
    binaryio = serial.Serial(port_name, *args, timeout=read_timeout, write_timeout=write_timeout, **kwargs)
    return SerialTextIOWrapper(binaryio, encoding=encoding, newline=newline)


class SerialTextIOWrapper:
    """Wraps a PySerial port for text I/O

    Used instead of io.TextIOWrapper for performance and consistency, since
    TextIOWrapper along with BufferedRWPair can introduce odd delays when
    using readline.
    """

    def __init__(self, io: serial.Serial, encoding="utf-8", newline="\n"):
        self.io = io
        self.encoding = encoding
        self.newline = newline

    def write(self, data: str) -> int | None:
        return self.io.write(data.encode(self.encoding))

    def writeline(self, data: str) -> int | None:
        return self.write(data + "\n")

    def readline(self) -> str:
        return self.io.readline().decode(self.encoding)
