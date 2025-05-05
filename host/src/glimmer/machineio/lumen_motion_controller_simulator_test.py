# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# Note: These tests use the Simulator to test the whole communication stack
# from Controller -> GCodeIO -> SerialIO.

import pytest

from glimmer.common.geometry import Vec2
from glimmer.simulator import Simulator, VirtualSerialSimulatorFixture, VirtualSerialSimulatorGCodeIOFixture

from .lumen_motion_controller import LumenMotionController
from .marlin_i2cio import MarlinI2CIO

type SimulatorAndControllerFixture = tuple[Simulator, LumenMotionController]


@pytest.fixture
def simulator_and_controller(
    virtual_serial_simulator: VirtualSerialSimulatorFixture,
    virtual_serial_simulator_gcodeio: VirtualSerialSimulatorGCodeIOFixture,
) -> SimulatorAndControllerFixture:
    virtual_serial_simulator.reset()
    i2cio = MarlinI2CIO(virtual_serial_simulator_gcodeio)
    return virtual_serial_simulator, LumenMotionController(gcodeio=virtual_serial_simulator_gcodeio, i2cio=i2cio)


def test_get_firmware_info(simulator_and_controller: SimulatorAndControllerFixture):
    _, controller = simulator_and_controller

    fw_info = controller.read_firmware_info()

    assert "Marlin" in fw_info
    assert fw_info == controller.state().firmware_info


def test_reset(simulator_and_controller: SimulatorAndControllerFixture):
    sim, controller = simulator_and_controller
    lumen = sim.lumen
    lumen.top_leds = (1, 2, 3, 4)
    lumen.bottom_leds = (4, 5, 6, 7)
    lumen.left_nozzle.enable_vacuum()
    lumen.right_nozzle.enable_vacuum()

    controller.reset()

    assert lumen.top_leds == (255, 255, 255, 255)
    assert lumen.bottom_leds == (255, 255, 255, 255)
    assert not lumen.left_nozzle.vacuum_enabled()
    assert not lumen.left_nozzle.pump_enabled()
    assert not lumen.left_nozzle.valve_enabled()
    assert not lumen.right_nozzle.vacuum_enabled()
    assert not lumen.right_nozzle.pump_enabled()
    assert not lumen.right_nozzle.valve_enabled()


def test_home(simulator_and_controller: SimulatorAndControllerFixture):
    sim, controller = simulator_and_controller

    controller.home(list(controller.state().axes.keys()))

    for axis_name in ["x", "y", "z", "a", "b"]:
        axis = controller.state().axes[axis_name]
        assert axis.homed
        assert axis.position == 0

    controller.move(dict(x=42, y=37))

    assert controller.state().axes["x"].position == 42
    assert controller.state().axes["y"].position == 37
    assert controller.state().axes["z"].position == 0
    assert controller.state().axes["z_left"].position == 0
    assert controller.state().axes["z_right"].position == 63

    assert sim.lumen.x_axis == 42
    assert sim.lumen.y_axis == 37
    assert sim.lumen.z_axis == 0


def test_move_constrains_axes(simulator_and_controller: SimulatorAndControllerFixture):
    _, controller = simulator_and_controller

    controller.move(dict(x=4000, y=4000, z=4000))
    assert controller.state().axes["x"].position < 1000
    assert controller.state().axes["y"].position < 1000
    assert controller.state().axes["z"].position < 100

    controller.move(dict(x=-4000, y=-4000, z=-4000))
    assert controller.state().axes["x"].position == 0
    assert controller.state().axes["y"].position == 0
    assert controller.state().axes["z"].position == 0


def test_move_backlash_compensation(simulator_and_controller: SimulatorAndControllerFixture):
    sim, controller = simulator_and_controller
    lumen = sim.lumen
    controller.settings.apply_axis_limits = False
    controller.set_backlash_compensation(enabled=True, direction=Vec2(1, 1))

    def reset():
        lumen.reset()
        lumen.axis_limits_enabled = False
        controller.reset()
        lumen.clear_movement_history()

    # Moving in the preferred direction shouldn't apply any additional moves.
    reset()
    controller.move(dict(x=10, y=5))
    assert lumen.movement_history == [(10, 5, 0, 0, 0)]

    # Moving against the preferred direction should add an extra move - one for the adjusted move, one for the final move.
    reset()
    controller.move(dict(x=-10, y=-5))
    assert lumen.movement_history == [(-11, -6, 0, 0, 0), (-10, -5, 0, 0, 0)]

    # Test movement with only one axis going against the direction.
    # y axis
    reset()
    controller.move(dict(x=10, y=-5))
    assert lumen.movement_history == [(10, -6, 0, 0, 0), (10, -5, 0, 0, 0)]
    # x axis
    reset()
    controller.move(dict(x=-10, y=5))
    assert lumen.movement_history == [(-11, 5, 0, 0, 0), (-10, 5, 0, 0, 0)]

    # Test movement of unrelated axes
    reset()
    controller.move(dict(z=10, a=12))
    assert lumen.movement_history == [(0, 0, 10, 12, 0)]

    # Test combined movement
    reset()
    controller.move(dict(x=-10, y=5, a=13))
    assert lumen.movement_history == [(-11, 5, 0, 13, 0), (-10, 5, 0, 13, 0)]

    # Test movement with explicitly disabling backlash compensation
    reset()
    controller.set_backlash_compensation(enabled=False)
    controller.move(dict(x=-10, y=-5))
    assert lumen.movement_history == [(-10, -5, 0, 0, 0)]


def test_move_virtual_z(simulator_and_controller: SimulatorAndControllerFixture):
    _, controller = simulator_and_controller
    controller.home(list(controller.state().axes.keys()))

    controller.move(dict(z_left=37))
    assert controller.state().axes["z"].position == 37
    assert controller.state().axes["z_left"].position == 37
    assert controller.state().axes["z_right"].position == 63 - 37

    controller.move(dict(z_right=37))
    assert controller.state().axes["z"].position == 63 - 37
    assert controller.state().axes["z_left"].position == 63 - 37
    assert controller.state().axes["z_right"].position == 37


def test_move_virtual_r(simulator_and_controller: SimulatorAndControllerFixture):
    _, controller = simulator_and_controller
    controller.home(list(controller.state().axes.keys()))

    controller.move(dict(r_left=360))
    assert controller.state().axes["a"].position == 360
    assert controller.state().axes["r_left"].position == 360

    controller.move(dict(r_right=-360))
    assert controller.state().axes["b"].position == -360
    assert controller.state().axes["r_right"].position == -360


def test_report_position(simulator_and_controller: SimulatorAndControllerFixture):
    sim, controller = simulator_and_controller
    sim.lumen.move_xyzab((1.23, 3.145, 4.2, 3.3, 178.01))

    report = controller.read_position()

    assert controller.state().axes["x"].position == report["x"] == 1.23
    assert controller.state().axes["y"].position == report["y"] == 3.145
    assert controller.state().axes["z"].position == report["z"] == 4.2
    assert controller.state().axes["a"].position == report["a"] == 3.3
    assert controller.state().axes["b"].position == report["b"] == 178.01

    # Virtual axes
    assert controller.state().axes["z_left"].position == 4.2
    assert controller.state().axes["z_right"].position == 58.8
    assert controller.state().axes["r_left"].position == 3.3
    assert controller.state().axes["r_right"].position == 178.01


def test_peripherals(simulator_and_controller: SimulatorAndControllerFixture):
    sim, controller = simulator_and_controller
    controller.set_light("top", 255, 127, 0, 255)
    controller.set_light("bottom", 0, 127, 255, 255)
    controller.enable_pump("left")
    controller.enable_valve("left")
    controller.enable_pump("right")
    controller.enable_valve("right")

    assert controller.state().lights["top"] == (255, 127, 0, 255)
    assert controller.state().lights["bottom"] == (0, 127, 255, 255)
    assert controller.state().pumps["left"] is True
    assert controller.state().pumps["right"] is True
    assert controller.state().valves["left"] is True
    assert controller.state().valves["right"] is True

    assert sim.lumen.top_leds == (255, 127, 0, 255)
    assert sim.lumen.bottom_leds == (0, 127, 255, 255)
    assert sim.lumen.left_nozzle.vacuum_enabled() is True
    assert sim.lumen.right_nozzle.vacuum_enabled() is True

    controller.set_light("top", 0, 0, 0, 0)
    controller.set_light("bottom", 0, 0, 0, 0)
    controller.disable_pump("left")
    controller.disable_valve("left")
    controller.disable_pump("right")
    controller.disable_valve("right")

    assert controller.state().lights["top"] == (0, 0, 0, 0)
    assert controller.state().lights["bottom"] == (0, 0, 0, 0)
    assert controller.state().pumps["left"] is False
    assert controller.state().pumps["right"] is False
    assert controller.state().valves["left"] is False
    assert controller.state().valves["right"] is False

    assert sim.lumen.top_leds == (0, 0, 0, 0)
    assert sim.lumen.bottom_leds == (0, 0, 0, 0)
    assert sim.lumen.left_nozzle.vacuum_enabled() is False
    assert sim.lumen.right_nozzle.vacuum_enabled() is False


def test_pressure(simulator_and_controller: SimulatorAndControllerFixture):
    sim, controller = simulator_and_controller
    assert controller.state().pressures["left"] == 0
    assert controller.state().pressures["right"] == 0

    sim.lumen.left_nozzle.set_pressure(1234)
    sim.lumen.right_nozzle.set_pressure(5678)

    resp = controller.read_pressure("left")
    assert resp == 1234
    assert controller.state().pressures["left"] == 1234

    resp = controller.read_pressure("right")
    assert resp == 5678
    assert controller.state().pressures["right"] == 5678
