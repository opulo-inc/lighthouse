# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import ExitStack

import pytest

from glimmer.machineio.serial_gcodeio import SerialGCodeIO
from glimmer.simulator.shells.machineio_shell import MachineIOShell

from .shells.background_shell import BackgroundShell
from .simulator import Simulator

type VirtualSerialSimulatorShellFixture = BackgroundShell


@pytest.fixture(scope="module")
def virtual_serial_simulator_shell() -> Generator[VirtualSerialSimulatorShellFixture]:
    """Support fixture for `virtual_serial_simulator` and friends, you shouldn't usually need to use this directly."""
    sim = Simulator()

    with BackgroundShell.create(simulator=sim, read_timeout=0.01) as bsim:
        yield bsim


type VirtualSerialSimulatorFixture = Simulator


@pytest.fixture(scope="module")
def virtual_serial_simulator(
    virtual_serial_simulator_shell: VirtualSerialSimulatorShellFixture,
) -> VirtualSerialSimulatorFixture:
    """Creates a "complete" simulator that listens on a virtual serial port and runs in the background. This is the
    heaviest way of using the simulator, but provides complete isolation - communication only happens via the
    virtual serial port."""
    return virtual_serial_simulator_shell.simulator


type VirtualSerialSimulatorGCodeIOFixture = SerialGCodeIO


@pytest.fixture(scope="module")
def virtual_serial_simulator_gcodeio(
    virtual_serial_simulator_shell: VirtualSerialSimulatorShellFixture,
) -> Generator[VirtualSerialSimulatorGCodeIOFixture]:
    """Creates a `SerialGCodeIO` instance that can be used to talk to the simulator."""
    with virtual_serial_simulator_shell.create_client_serialio(read_timeout=0.01) as sio:
        gcodeio = SerialGCodeIO()
        gcodeio.connect_to_io(sio)
        try:
            yield gcodeio
        finally:
            gcodeio.disconnect()


type VirtualSerialSimulatorMachineIOFixture = MachineIOShell


@pytest.fixture(scope="function")
def virtual_serial_simulator_machineio(
    virtual_serial_simulator_shell: VirtualSerialSimulatorShellFixture,
) -> MachineIOShell:
    """Creates a `MachineIOStub` instance that can be used to talk to the simulator."""
    stack = ExitStack()

    def create_serial_io(port: str | None):
        return stack.enter_context(virtual_serial_simulator_shell.create_client_serialio(read_timeout=0.01))

    with stack:
        return MachineIOShell(
            simulator=virtual_serial_simulator_shell.simulator,
            create_serial_io=create_serial_io,
        )
