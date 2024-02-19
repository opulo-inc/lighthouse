# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import re
from decimal import Decimal

from vignettes.common.color import ColorWheel
from vignettes.common.log import log
from vignettes.control.concurrency.timeout import Timeout, TimeoutLike, format_seconds


def encode(**pairs) -> str:
    """Simple G-code command encoder.

    Example:

        > encode(g=0, x=200, y=300.4)
        G0 X200 Y300.4
    """
    encoded = []

    for k, v in pairs.items():
        v_processed = v
        match v:
            case True:
                v_processed = "1"
            case False:
                v_processed = "0"
            case int():
                v_processed = f"{v}"
            case float() | Decimal():
                v_processed = f"{v:0.6f}"
            case None:
                continue
            case _:
                msg = f"Unsupported type {type(v)}"
                raise ValueError(msg)

        encoded.append(f"{k.upper()}{v_processed}")

    return " ".join(encoded)


_GCODE_PAIR_EXPR = re.compile(r"(([a-zA-Z])(-?\d*\.?\d*)\s?)")


def decode(value: str) -> dict[str, Decimal]:
    pairs = {}

    for match in _GCODE_PAIR_EXPR.finditer(value):
        _, name, val = match.groups()
        pairs[name.upper()] = Decimal(val if val else 0)

    return pairs


class GCodeSession:
    """GCode sender and receiver

    Provides an RPC-like interface for sending gcode and getting responses from
    a connected device.
    """

    def __init__(self, io, *, timeout: TimeoutLike = 10):
        self.io = io
        self.timeout = Timeout.ensure_timeout(timeout)
        self.request_count = 0
        self._color_wheel = ColorWheel(hue_step=0.15)

    def request(self, cmd: str, *, include_all=False) -> str:
        self.request_count += 1
        color = self._color_wheel.next()
        log_prefix = f"[{color}]{self.request_count}[/]"

        log(f"{log_prefix} 🡲 {cmd}")

        self.io.writeline(cmd)

        lines = []

        self.timeout.reset()

        while not self.timeout.expired:
            line = self.io.readline().strip()

            log(f"{log_prefix} 🡰 {line!r}")

            if include_all:
                lines.append(line)

            if line.startswith("busy:"):
                self.timeout.reset()
                continue

            if line.startswith("ok"):
                break

            if line and not include_all:
                lines.append(line)

        else:
            log(f"{log_prefix} 🡰 Timeout after {self.timeout}")
            msg = f"Didn't receive a response within {format_seconds(self.timeout.duration)}"
            raise TimeoutError(msg)

        return "\n".join(lines)
