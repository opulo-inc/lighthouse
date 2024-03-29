# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# Note: These tests use the Simulator to test the whole communication stack
# from Controller -> GCodeSession -> SerialIO.

import os
import pty

import pytest

import glimmer.machine.simulator
from glimmer.base.threading import BaseThread
from glimmer.machine import serialio
from glimmer.machine.controller import LumenController
from glimmer.machine.gcode_session import GCodeSession


@pytest.fixture(scope="module")
def simulator():
    server_fd, client_fd = pty.openpty()
    server_port = os.fdopen(server_fd, mode="w+", buffering=1)
    client_port_name = os.ttyname(client_fd)

    sim = glimmer.machine.simulator.LumenSimulator(port=server_port)
    server = BaseThread(sim.run)

    # TODO: Fix GCodeSession not to block on read if at all possible
    client_port = serialio.open(client_port_name, read_timeout=0.1)
    session = GCodeSession(client_port)

    server.start()
    session.start()

    try:
        yield sim, session
    finally:
        print("done")
        session.stop()
        sim.stop = True
        server.stop()


def test_get_firmware_info(simulator):
    _, session = simulator
    ctrl = LumenController(session)

    fw_info = ctrl.read_firmware_info()

    assert "Marlin" in fw_info
    assert fw_info == ctrl.state.firmware_info


def test_reset(simulator):
    sim, session = simulator
    ctrl = LumenController(session)

    sim.state.top_leds = (1, 2, 3)
    sim.state.bottom_leds = (4, 5, 6)
    sim.state.left_pump = True
    sim.state.right_pump = True
    sim.state.left_valve = True
    sim.state.right_valve = True
    sim.state.steppers_enabled = False

    ctrl.reset()

    assert sim.state.top_leds == (0, 0, 0)
    assert sim.state.bottom_leds == (0, 0, 0)
    assert not sim.state.left_pump
    assert not sim.state.right_pump
    assert not sim.state.left_valve
    assert not sim.state.right_valve
    assert sim.state.steppers_enabled
