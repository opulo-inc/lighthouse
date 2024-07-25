# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import os
import pty

import pytest

from glimmer.common.threading.base import BaseThread
from glimmer.simulator import LumenSimulator
from glimmer.subsystems.machineio import _marlin_i2cio, _pyserial_serialio, _serial_gcodeio


@pytest.fixture(scope="module")
def virtual_serial_port():
    server_fd, client_fd = pty.openpty()
    client_tty = os.ttyname(client_fd)

    yield server_fd, client_tty

    os.close(server_fd)


@pytest.fixture(scope="module")
def simulator(virtual_serial_port):
    server_fd, _ = virtual_serial_port

    sim = LumenSimulator(fd=server_fd)
    thread = BaseThread(sim.run)

    thread.start()

    try:
        yield sim
    finally:
        sim.stop = True
        thread.stop()


@pytest.fixture(scope="module")
def simulator_gcodeio(virtual_serial_port, simulator):
    _, client_port_name = virtual_serial_port
    client_port = _pyserial_serialio.open(client_port_name)
    session = _serial_gcodeio.SerialGCodeIO(client_port)

    session.start()
    try:
        yield session
    finally:
        session.stop()


@pytest.fixture(scope="module")
def simulator_i2cio(simulator_gcodeio):
    return _marlin_i2cio.MarlinI2CIO(simulator_gcodeio)
