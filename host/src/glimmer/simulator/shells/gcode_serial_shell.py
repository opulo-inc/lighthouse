# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from glimmer.machineio.serialio import ISerialTextIO

from .gcode_shell import GCodeShell


@dataclass(kw_only=True)
class GCodeSerialShell:
    """A wrapper for `GCodeShell` that reads commands from a serial port (real or virtual) and writes replies back."""

    io: ISerialTextIO
    gcode_shell: GCodeShell

    def process_once(self):
        try:
            line = self.io.readline()
            replies = self.gcode_shell.execute(line)
            self.io.writelines(replies)
            return True  # noqa: TRY300

        except TimeoutError:
            return False

        finally:
            replies = self.gcode_shell.tick()
            self.io.writelines(replies)
