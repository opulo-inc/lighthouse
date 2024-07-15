# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import io
from typing import cast

from serial import Serial

from glimmer.services.gcodeio import serialio


def test_serialtextio():
    binaryio = io.BytesIO()
    dev = serialio.SerialTextIO(
        cast(Serial, binaryio),
    )

    count = dev.writeline("Hello!")
    assert count == len("Hello!\n")

    assert binaryio.getvalue() == b"Hello!\n"

    _ = binaryio.seek(0)

    line = dev.readline()

    assert line == "Hello!\n"
