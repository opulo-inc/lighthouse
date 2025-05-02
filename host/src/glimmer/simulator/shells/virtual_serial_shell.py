# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass

from glimmer.machineio.pty_serialio import (
    VirtualSerialPort,
    VirtualSerialPortIO,
    create_virtual_serial_port,
)
from glimmer.simulator.simulator import Simulator

from .gcode_serial_shell import GCodeSerialShell
from .gcode_shell import GCodeShell


@dataclass(kw_only=True)
class VirtualSerialShell:
    """Creates and listens on a virtual serial port for GCode commands and relays those through GCodeShell. This is
    essentially a full simulator for the Marlin-based Lumen motherboard.

    This can be run in the background using `BackgroundShell`. Cameras can be simulated using `CameraIOShell` and
    `MJPEGStreamShell`.
    """

    simulator: Simulator
    port: VirtualSerialPort
    serialio: VirtualSerialPortIO
    gcode_shell: GCodeShell
    serial_shell: GCodeSerialShell

    @classmethod
    @contextmanager
    def create(cls, *, simulator: Simulator | None, read_timeout: float = 0.01) -> Generator[VirtualSerialShell]:
        if simulator is None:
            simulator = Simulator()

        with create_virtual_serial_port() as port:
            io = port.create_server_io(read_timeout=read_timeout)
            gcode_shell = GCodeShell(simulator=simulator)
            serial_shell = GCodeSerialShell(io=io, gcode_shell=gcode_shell)
            yield cls(
                simulator=simulator,
                port=port,
                serialio=io,
                gcode_shell=gcode_shell,
                serial_shell=serial_shell,
            )

    def process_once(self) -> bool:
        return self.serial_shell.process_once()
