# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator

import pytest

from glimmer.machineio.pyserialio import PySerialTextIO
from glimmer.machineio.serial_gcodeio import SerialGCodeIO
from glimmer.simulator.shells.machineio_shell import MachineIOShell

from .shells.background_shell import BackgroundShell
from .simulator import Simulator

type VirtualSerialSimulatorFixture = Simulator


@pytest.fixture(scope="module")
def virtual_serial_simulator(
    virtual_serial_simulator_shell: VirtualSerialSimulatorShellFixture,
) -> VirtualSerialSimulatorFixture:
    """Creates a "complete" simulator that listens on a virtual serial port and runs in the background. This is the
    heaviest way of using the simulator, but provides complete isolation - communication only happens via the
    virtual serial port."""
    return virtual_serial_simulator_shell.simulator


type VirtualSerialSimulatorIOFixture = PySerialTextIO


@pytest.fixture(scope="module")
def virtual_serial_simulator_io(
    virtual_serial_simulator_shell: VirtualSerialSimulatorShellFixture,
) -> Generator[VirtualSerialSimulatorIOFixture]:
    """Creates a `SerialTextIO` instance that can be used to talk to the simulator via gcode."""
    with virtual_serial_simulator_shell.create_client_serialio(read_timeout=0.01) as io:
        yield io


type VirtualSerialSimulatorGCodeIOFixture = SerialGCodeIO


@pytest.fixture(scope="module")
def virtual_serial_simulator_gcodeio(
    virtual_serial_simulator_io: VirtualSerialSimulatorIOFixture,
) -> Generator[VirtualSerialSimulatorGCodeIOFixture]:
    """Creates a `SerialGCodeIO` instance that can be used to talk to the simulator."""
    gcodeio = SerialGCodeIO()

    gcodeio.connect_to_io(virtual_serial_simulator_io)
    try:
        yield gcodeio
    finally:
        gcodeio.disconnect()


type VirtualSerialSimulatorMachineIOFixture = MachineIOShell


@pytest.fixture(scope="function")
def virtual_serial_simulator_machineio(
    virtual_serial_simulator_shell, virtual_serial_simulator_gcodeio
) -> MachineIOShell:
    """Creates a `MachineIOStub` instance that can be used to talk to the simulator."""
    gcodeio = virtual_serial_simulator_gcodeio

    return MachineIOShell.create_from_simulator_gcodeio(
        simulator=virtual_serial_simulator_shell.simulator,
        gcodeio=gcodeio,
    )


type VirtualSerialSimulatorShellFixture = BackgroundShell


@pytest.fixture(scope="module")
def virtual_serial_simulator_shell() -> Generator[VirtualSerialSimulatorShellFixture]:
    """Support fixture for `virtual_serial_simulator` and friends, you shouldn't usually need to use this directly."""
    sim = Simulator()

    with BackgroundShell.create(simulator=sim, read_timeout=0.01) as bsim:
        yield bsim
