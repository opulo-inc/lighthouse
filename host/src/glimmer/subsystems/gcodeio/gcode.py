# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""G-code encoding and parsing"""

from decimal import Decimal
from types import SimpleNamespace
from typing import override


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


class Command:
    """A single G-code command, typically created by parse()"""

    __slots__ = ("cmd", "params", "message", "comment")

    def __init__(
        self,
        cmd: str,
        *,
        params: dict[str, str],
        message: str | None = None,
        comment: str | None = None,
    ):
        super().__init__()
        self.cmd = cmd
        self.params = params
        self.message = message
        self.comment = comment

    def _get[T](self, k: str, default: T | None) -> T | str:
        k = k.upper()
        v = self.params.get(k, None)
        if v is None:
            if default is not None:
                return default

            msg = f"{k} not in command"
            raise KeyError(msg)
        return v

    def decimal(self, k: str, default: Decimal | None = None) -> Decimal:
        v = self._get(k, default)
        return Decimal(v)

    def float(self, k: str, default: float | None = None) -> float:
        v = self._get(k, default)
        return float(v)

    def int(self, k: str, default: int | None = None) -> int:
        v = self._get(k, default)
        return int(v)

    def string(self, k: str, default: str | None = None) -> str:
        return self._get(k, default)

    def __contains__(self, key: str):
        return key.upper() in self.params

    @override
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} cmd={self.cmd} params={self.params} message={self.message} comment={self.comment}>"


def parse(line: str):
    """Parses a given line of G-Code and returns a single Command.

    Returns None for an empty line, raises ValueError for an invalid line.
    """
    comment = None
    message = None
    params = dict()

    if ";" in line:
        line, comment = line.split(";", 1)

    line = line.strip()

    if not line and not comment:
        return None

    if not line and comment:
        return Command(cmd="", params={}, comment=comment)

    cmd_and_params = line.split(" ", 1)

    if len(cmd_and_params) == 1:
        cmd_and_params.append("")

    cmd, raw_params = cmd_and_params

    is_msg_command = cmd in ("M117", "M118", "M485")
    is_standard_command = len(cmd) > 1 and cmd.startswith(("G", "M")) and cmd[1].isdigit()
    is_extended_command = len(cmd) > 2 and not cmd[1].isdigit()

    if is_msg_command:
        message = raw_params
    elif is_standard_command:
        params = _parse_standard_params(raw_params)
    elif is_extended_command:
        params = _parse_extended_params(raw_params)
    else:
        msg = f"Couldn't parse line {line}"
        raise ValueError(msg)

    return Command(cmd=cmd, params=params, message=message, comment=comment)


def _parse_standard_params(raw_params: str):
    """Parses standard G-code parameters like X3.14 Y-0.0034"""
    parts = raw_params.split(" ")
    params = {}

    for p in parts:
        c, val = p[:1], p[1:]
        params[c.upper()] = val

    return params


def _parse_extended_params(raw_params: str):
    """Parses extended G-code parameters like THING=123"""
    parts = raw_params.split(" ")
    params = {}

    if not parts:
        return params

    for p in parts:
        if "=" not in p:
            continue

        c, val = p.split("=", 1)
        params[c.upper()] = val

    return params


def parse_position_report(line: str):
    """Parses a standard M114 position report, for example:

    > X:0.00 Y:127.00 Z:145.00 E:0.00 Count X:0 Y:10160 Z:116000

    Will parse as:

    > SimpleNamespace(x=0, y=127, z=145, e=0)
    """
    # Deal with unrelated lines in the response, such as echo and such. This
    # currently has a hard assumption that the report line will always start
    # with the X axis.
    lines = line.split("\n")
    for candidate in lines:
        if candidate.startswith("X:"):
            line = candidate
            break
    else:
        msg = f"No position report could be parsed from {line}"
        raise ValueError(msg)

    results = dict()
    parts = line.split(" ")

    for part in parts:
        # Ignore internal units
        if part.lower() == "count":
            break

        axis, value = part.split(":")

        results[axis.lower()] = Decimal(value)

    return SimpleNamespace(**results)
