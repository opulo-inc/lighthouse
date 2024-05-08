# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# Note: These tests use the Simulator to test the whole communication stack
# from Controller -> GCodeSession -> SerialIO.

import os
import pty
from decimal import Decimal

import pytest

import glimmer.machine.simulator
from glimmer.base.threading import BaseThread
from glimmer.machine import serialio
from glimmer.machine.controller import LumenController
from glimmer.machine.gcodeio import GCodeIO


@pytest.fixture(scope="module")
def virtual_serial_port():
    server_fd, client_fd = pty.openpty()
    client_tty = os.ttyname(client_fd)

    yield server_fd, client_tty

    os.close(server_fd)


@pytest.fixture(scope="module")
def simulator(virtual_serial_port):
    server_fd, _ = virtual_serial_port

    sim = glimmer.machine.simulator.LumenSimulator(fd=server_fd)
    thread = BaseThread(sim.run)

    thread.start()

    try:
        yield sim
    finally:
        sim.stop = True
        thread.stop()


@pytest.fixture(scope="module")
def session(virtual_serial_port, simulator):
    _, client_port_name = virtual_serial_port
    client_port = serialio.open(client_port_name)
    session = GCodeIO(client_port)

    session.start()
    try:
        yield session
    finally:
        session.stop()


@pytest.fixture()
def controller(simulator, session):
    simulator.reset()
    return LumenController(session)


def test_get_firmware_info(controller):
    fw_info = controller.read_firmware_info()

    assert "Marlin" in fw_info
    assert fw_info == controller.state.firmware_info


def test_reset(simulator, controller) -> None:
    sim_state = simulator.state
    sim_state.top_leds = (1, 2, 3, 4)
    sim_state.bottom_leds = (4, 5, 6, 7)
    sim_state.left_pump = True
    sim_state.right_pump = True
    sim_state.left_valve = True
    sim_state.right_valve = True
    sim_state.steppers_enabled = False

    controller.reset()

    assert sim_state.top_leds == (255, 255, 255, 0)
    assert sim_state.bottom_leds == (255, 255, 255, 0)
    assert not sim_state.left_pump
    assert not sim_state.right_pump
    assert not sim_state.left_valve
    assert not sim_state.right_valve
    assert sim_state.steppers_enabled


def test_move(simulator, controller):
    controller.home(*controller.state.axes)

    for axis in controller.state.axes.values():
        assert axis.homed
        assert axis.position == 0

    controller.move(x=Decimal(42), y=Decimal(37))

    assert controller.state.axes["x"].position == 42
    assert controller.state.axes["y"].position == 37
    assert controller.state.axes["z"].position == 0

    assert simulator.state.x_axis == 42
    assert simulator.state.y_axis == 37
    assert simulator.state.z_axis == 0


def test_report_position(simulator, controller):
    simulator.state.x_axis = Decimal("1.23")
    simulator.state.y_axis = Decimal("3.145")
    simulator.state.z_axis = Decimal("4.2")
    simulator.state.a_axis = Decimal("3.3")
    simulator.state.b_axis = Decimal("178.01")

    report = controller.read_position()

    assert controller.state.axes["x"].position == report.x == Decimal("1.23")
    assert controller.state.axes["y"].position == report.y == Decimal("3.145")
    assert controller.state.axes["z"].position == report.z == Decimal("4.2")
    assert controller.state.axes["a"].position == report.a == Decimal("3.3")
    assert controller.state.axes["b"].position == report.b == Decimal("178.01")


def test_peripherals(simulator, controller):
    controller.set_light("top", (255, 127, 0, 255))
    controller.set_light("bottom", (0, 127, 255, 255))
    controller.enable_pump("left")
    controller.enable_valve("left")
    controller.enable_pump("right")
    controller.enable_valve("right")

    assert controller.state.lights["top"] == (255, 127, 0, 255)
    assert controller.state.lights["bottom"] == (0, 127, 255, 255)
    assert controller.state.pumps["left"] is True
    assert controller.state.pumps["right"] is True
    assert controller.state.valves["left"] is True
    assert controller.state.valves["right"] is True

    assert simulator.state.top_leds == (255, 127, 0, 255)
    assert simulator.state.bottom_leds == (0, 127, 255, 255)
    assert simulator.state.left_pump is True
    assert simulator.state.right_pump is True
    assert simulator.state.left_valve is True
    assert simulator.state.right_valve is True

    controller.set_light("top", (0, 0, 0, 0))
    controller.set_light("bottom", (0, 0, 0, 0))
    controller.disable_pump("left")
    controller.disable_valve("left")
    controller.disable_pump("right")
    controller.disable_valve("right")

    assert controller.state.lights["top"] == (0, 0, 0, 0)
    assert controller.state.lights["bottom"] == (0, 0, 0, 0)
    assert controller.state.pumps["left"] is False
    assert controller.state.pumps["right"] is False
    assert controller.state.valves["left"] is False
    assert controller.state.valves["right"] is False

    assert simulator.state.top_leds == (0, 0, 0, 0)
    assert simulator.state.bottom_leds == (0, 0, 0, 0)
    assert simulator.state.left_pump is False
    assert simulator.state.right_pump is False
    assert simulator.state.left_valve is False
    assert simulator.state.right_valve is False


def test_pressure(simulator, controller):
    assert controller.state.pressures["left"] == 0
    assert controller.state.pressures["right"] == 0

    simulator.state.left_pressure = 1234
    simulator.state.right_pressure = 5678

    resp = controller.read_pressure("left")
    assert simulator.state.i2c_mux == 1
    assert resp == 1234
    assert controller.state.pressures["left"] == 1234

    resp = controller.read_pressure("right")
    assert simulator.state.i2c_mux == 2
    assert resp == 5678
    assert controller.state.pressures["right"] == 5678
