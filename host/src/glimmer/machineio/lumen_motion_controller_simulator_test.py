# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# Note: These tests use the Simulator to test the whole communication stack
# from Controller -> GCodeIO -> SerialIO.

import pytest

from glimmer.common.geometry import Vec2D
from glimmer.machineio.marlin_i2cio import MarlinI2CIO
from glimmer.machineio.serial_gcodeio import SerialGCodeIO
from glimmer.simulator.lumen_simulator import LumenSimulator

from .lumen_motion_controller import LumenMotionController
from .motion_controller import IMotionController


@pytest.fixture
def controller(
    simulator: LumenSimulator, simulator_gcodeio: SerialGCodeIO, simulator_i2cio: MarlinI2CIO
) -> LumenMotionController:
    simulator.reset()
    return LumenMotionController(gcodeio=simulator_gcodeio, i2cio=simulator_i2cio)


def test_get_firmware_info(controller: IMotionController):
    fw_info = controller.read_firmware_info()

    assert "Marlin" in fw_info
    assert fw_info == controller.state().firmware_info


def test_reset(simulator: LumenSimulator, controller: IMotionController) -> None:
    sim_state = simulator.state
    sim_state.top_leds = (1, 2, 3, 4)
    sim_state.bottom_leds = (4, 5, 6, 7)
    sim_state.left_pump = True
    sim_state.right_pump = True
    sim_state.left_valve = True
    sim_state.right_valve = True
    sim_state.steppers_enabled = False

    controller.reset()

    assert sim_state.top_leds == (255, 255, 255, 255)
    assert sim_state.bottom_leds == (255, 255, 255, 255)
    assert not sim_state.left_pump
    assert not sim_state.right_pump
    assert not sim_state.left_valve
    assert not sim_state.right_valve
    assert sim_state.steppers_enabled


def test_move(simulator: LumenSimulator, controller: IMotionController):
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

    assert simulator.state.x_axis == 42
    assert simulator.state.y_axis == 37
    assert simulator.state.z_axis == 0


def test_move_constrains_axes(simulator: LumenSimulator, controller: LumenMotionController):
    controller.move(dict(x=4000, y=4000, z=4000))
    assert controller.state().axes["x"].position < 1000
    assert controller.state().axes["y"].position < 1000
    assert controller.state().axes["z"].position < 100

    controller.move(dict(x=-4000, y=-4000, z=-4000))
    assert controller.state().axes["x"].position == 0
    assert controller.state().axes["y"].position == 0
    assert controller.state().axes["z"].position == 0


def test_move_backlash_compensation(simulator, controller: LumenMotionController):
    simulator.record = True
    controller.settings.apply_axis_limits = False
    controller.set_backlash_compensation(enabled=True, direction=Vec2D(1, 1))

    # Moving in the preferred direction shouldn't apply any additional moves.
    controller.reset()
    simulator.reset()
    controller.move(dict(x=10, y=5))
    # One for the initial state, one for the move.
    assert len(simulator.history) == 2
    assert simulator.history[-1].x_axis == 10
    assert simulator.history[-1].y_axis == 5

    # Moving against the preferred direction should add an extra move.
    controller.reset()
    simulator.reset()
    controller.move(dict(x=-10, y=-5))
    # One for initial state, one for the adjusted move, one for the final move.
    assert len(simulator.history) == 3
    assert simulator.history[-2].x_axis == -11
    assert simulator.history[-2].y_axis == -6
    assert simulator.history[-1].x_axis == -10
    assert simulator.history[-1].y_axis == -5

    # Test movement with only one axis going against the direction.
    # y axis
    controller.reset()
    simulator.reset()
    controller.move(dict(x=10, y=-5))
    assert len(simulator.history) == 3
    assert simulator.history[-2].x_axis == 10
    assert simulator.history[-2].y_axis == -6
    assert simulator.history[-1].x_axis == 10
    assert simulator.history[-1].y_axis == -5
    # x axis
    controller.reset()
    simulator.reset()
    controller.move(dict(x=-10, y=5))
    assert len(simulator.history) == 3
    assert simulator.history[-2].x_axis == -11
    assert simulator.history[-2].y_axis == 5
    assert simulator.history[-1].x_axis == -10
    assert simulator.history[-1].y_axis == 5

    # Test movement of unrelated axes
    controller.reset()
    simulator.reset()
    controller.move(dict(z=10, a=12))
    assert len(simulator.history) == 2
    assert simulator.history[-1].x_axis == 0
    assert simulator.history[-1].y_axis == 0
    assert simulator.history[-1].z_axis == 10
    assert simulator.history[-1].a_axis == 12

    # Test combined movement
    controller.reset()
    simulator.reset()
    controller.move(dict(x=-10, y=5, a=13))
    assert len(simulator.history) == 3
    assert simulator.history[-1].x_axis == -10
    assert simulator.history[-1].y_axis == 5
    assert simulator.history[-1].a_axis == 13

    # Test movement with explicitly disabling backlash compensation
    controller.reset()
    controller.set_backlash_compensation(enabled=False)
    simulator.reset()
    controller.move(dict(x=-10, y=-5))
    assert len(simulator.history) == 2
    assert simulator.history[-1].x_axis == -10
    assert simulator.history[-1].y_axis == -5


def test_move_virtual_z(simulator: LumenSimulator, controller: IMotionController):
    controller.home(list(controller.state().axes.keys()))

    controller.move(dict(z_left=37))
    assert controller.state().axes["z"].position == 37
    assert controller.state().axes["z_left"].position == 37
    assert controller.state().axes["z_right"].position == 63 - 37

    controller.move(dict(z_right=37))
    assert controller.state().axes["z"].position == 63 - 37
    assert controller.state().axes["z_left"].position == 63 - 37
    assert controller.state().axes["z_right"].position == 37


def test_move_virtual_r(simulator: LumenSimulator, controller: IMotionController):
    controller.home(list(controller.state().axes.keys()))

    controller.move(dict(r_left=360))
    assert controller.state().axes["a"].position == 360
    assert controller.state().axes["r_left"].position == 360

    controller.move(dict(r_right=-360))
    assert controller.state().axes["b"].position == -360
    assert controller.state().axes["r_right"].position == -360


def test_report_position(simulator: LumenSimulator, controller: IMotionController):
    simulator.state.x_axis = 1.23
    simulator.state.y_axis = 3.145
    simulator.state.z_axis = 4.2
    simulator.state.a_axis = 3.3
    simulator.state.b_axis = 178.01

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


def test_peripherals(simulator: LumenSimulator, controller: IMotionController):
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

    assert simulator.state.top_leds == (255, 127, 0, 255)
    assert simulator.state.bottom_leds == (0, 127, 255, 255)
    assert simulator.state.left_pump is True
    assert simulator.state.right_pump is True
    assert simulator.state.left_valve is True
    assert simulator.state.right_valve is True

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

    assert simulator.state.top_leds == (0, 0, 0, 0)
    assert simulator.state.bottom_leds == (0, 0, 0, 0)
    assert simulator.state.left_pump is False
    assert simulator.state.right_pump is False
    assert simulator.state.left_valve is False
    assert simulator.state.right_valve is False


def test_pressure(simulator: LumenSimulator, controller: IMotionController):
    assert controller.state().pressures["left"] == 0
    assert controller.state().pressures["right"] == 0

    simulator.state.left_pressure = 1234
    simulator.state.right_pressure = 5678

    resp = controller.read_pressure("left")
    assert simulator.state.i2c_mux == 1
    assert resp == 1234
    assert controller.state().pressures["left"] == 1234

    resp = controller.read_pressure("right")
    assert simulator.state.i2c_mux == 2
    assert resp == 5678
    assert controller.state().pressures["right"] == 5678
