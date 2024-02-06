# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from decimal import Decimal

from vignettes.common import log


def encode(**pairs) -> str:
    """Simple GCODE command encoder.

    Example:

        > encode(g=0, x=200, y=300.4)
        G0 X200 Y300.4
    """
    encoded = []

    for k, v in pairs.items():
        v_processed = v
        match v:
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


class Sender:
    """Basic GCODE sender"""

    def __init__(self, io):
        self.io = io

    def send(self, cmd: str) -> str:
        log(f"GCODE send >> {cmd}")

        self.io.writeline(cmd)

        lines = []

        while True:
            line = self.io.readline()

            log(f"GCODE recv << {line.strip()}")

            if line.startswith("ok"):
                break

            lines.append(line)

        return "\n".join(lines)

    __call__ = send
