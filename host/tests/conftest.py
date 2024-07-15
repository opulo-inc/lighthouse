# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import os
import pty

import loglady.testing
import pytest

# import logging so that configure() gets called.
import glimmer.common.logging  # noqa: F401 # pyright: ignore[reportUnusedImport]
from glimmer.common.threading.base import BaseThread
from glimmer.machine.simulator import LumenSimulator
from glimmer.services.gcodeio import serialio
from glimmer.services.gcodeio.gcodeio import GCodeIO


@pytest.fixture(scope="session", autouse=True)
def _configure_logging():  # pyright: ignore[reportUnusedFunction]
    _ = loglady.testing.configure_for_tests()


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
    client_port = serialio.open(client_port_name)
    session = GCodeIO(client_port)

    session.start()
    try:
        yield session
    finally:
        session.stop()
