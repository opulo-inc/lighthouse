# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager, suppress
from dataclasses import dataclass

from glimmer.common.threading.looping import LoopingThread
from glimmer.common.threading.promise import CancelledError
from glimmer.machineio.pty_serialio import (
    VirtualSerialPort,
    VirtualSerialPortIO,
)
from glimmer.machineio.pyserialio import PySerialTextIO
from glimmer.simulator.simulator import Simulator

from .gcode_serial_shell import GCodeSerialShell
from .gcode_shell import GCodeShell
from .virtual_serial_shell import VirtualSerialShell


@dataclass(kw_only=True)
class BackgroundShell:
    """Runs a background thread that listens on a virtual serial port for GCode commands, essentially a "full stack"
    simulator.

    This is essentially the `VirtualSerialShell` running in a thread. The main thread can use `create_client_serialio()`
    to get a `PySerialTextIO` instance that can talk to the simulator.
    """

    simulator: Simulator
    thread: LoopingThread
    port: VirtualSerialPort
    serialio: VirtualSerialPortIO
    gcode_shell: GCodeShell
    serial_shell: GCodeSerialShell
    virtual_serial_shell: VirtualSerialShell

    @classmethod
    @contextmanager
    def create(cls, *, simulator: Simulator | None = None, read_timeout: float = 1) -> Generator[BackgroundShell]:
        if simulator is None:
            simulator = Simulator()

        with VirtualSerialShell.create(simulator=simulator, read_timeout=read_timeout) as virtual_serial_shell:

            def thread_fn():
                virtual_serial_shell.process_once()

            thread = LoopingThread(thread_fn)

            instance = cls(
                simulator=simulator,
                thread=thread,
                port=virtual_serial_shell.port,
                serialio=virtual_serial_shell.serialio,
                gcode_shell=virtual_serial_shell.gcode_shell,
                serial_shell=virtual_serial_shell.serial_shell,
                virtual_serial_shell=virtual_serial_shell,
            )

            thread.start()
            try:
                yield instance

            finally:
                thread.stop()
                # re-raise any exceptions seen in the thread.
                with suppress(CancelledError):
                    thread.result()

    @contextmanager
    def create_client_serialio(self, *, read_timeout: float = 0.01) -> Generator[PySerialTextIO]:
        io = PySerialTextIO.open(self.port.client_tty, read_timeout=read_timeout)

        try:
            yield io
        finally:
            io.close()
