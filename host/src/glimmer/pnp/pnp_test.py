# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.common.math import Vec2D
from glimmer.common.math.angle import Angle
from glimmer.common.math.vec3d import Vec3D

from .errors import (
    InvalidNozzleError,
    NotCalibratedError,
    NotConnectedError,
    NotHomedError,
    NozzleAlreadyHasPartError,
    NozzleDoesntHavePartError,
)
from .pnp import PickAndPlace
from .types import CameraIOStub, MachineIOStub


def make_pnp(*, connected: bool = False, homed: bool = False, xy_offset: Vec2D | None = None):
    machineio = MachineIOStub()
    cameraio = CameraIOStub()
    pnp = PickAndPlace(machineio=machineio, cameraio=cameraio)

    if connected:
        pnp.handle_machine_connected()

    pnp._update_state(  # pyright: ignore[reportPrivateUsage]
        homed=homed,
        xy_calibrated=bool(xy_offset),
        xy_offset=xy_offset if xy_offset else Vec2D(0, 0),
    )

    return pnp, machineio, cameraio


def test_construction_initial_state():
    pnp, _, _ = make_pnp()
    state = pnp.state()
    assert not state.connected
    assert not state.homed
    assert not state.xy_calibrated
    assert "left" in state.nozzles
    assert "right" in state.nozzles


def test_connect_disconnect():
    pnp, _, _ = make_pnp()

    pnp.handle_machine_connected()

    state = pnp.state()
    assert state.connected
    assert not state.homed

    # force specific state so we can test disconnection.
    pnp._update_state(homed=True, xy_calibrated=True, xy_offset=Vec2D(-1, 2))  # pyright: ignore[reportPrivateUsage]

    pnp.handle_machine_disconnected()

    state = pnp.state()
    assert not state.connected
    assert not state.homed
    assert not state.xy_calibrated
    assert state.xy_offset == Vec2D(0, 0)


def test_uncalibrated_move_not_connected():
    pnp, _, _ = make_pnp()

    with pytest.raises(NotConnectedError):
        pnp.uncalibrated_move(1, 2)


def test_uncalibrated_move_not_homed():
    pnp, _, _ = make_pnp(connected=True)

    with pytest.raises(NotHomedError):
        pnp.uncalibrated_move(1, 2)


def test_uncalibrated_move():
    pnp, machineio, _ = make_pnp(connected=True, homed=True)

    result = pnp.uncalibrated_move(1, 2)

    assert result == Vec2D(1, 2)
    assert pnp.state().head_location == result

    events = iter(machineio.events)
    assert next(events).action == "move_safe_z"
    assert next(events).action == "move_xy"
    assert next(events).action == "finish_moves"


def test_uncalibrated_move_no_safe_z():
    pnp, machineio, _ = make_pnp(connected=True, homed=True)

    result = pnp.uncalibrated_move(1, 2, safe_z=False)

    assert result == Vec2D(1, 2)
    assert pnp.state().head_location == result

    events = iter(machineio.events)
    assert next(events).action == "move_xy"
    assert next(events).action == "finish_moves"


def test_uncalibrated_move_constraints():
    pnp, machineio, _ = make_pnp(connected=True, homed=True)

    result = pnp.uncalibrated_move(1000, -20, safe_z=False)

    assert result == Vec2D(pnp.config.axes_limits.end.x, pnp.config.axes_limits.start.y)
    assert pnp.state().head_location == result

    events = iter(machineio.events)
    assert next(events) == MachineIOStub.Event("move_xy", dict(x=result.x, y=result.y))


def test_move_not_calibrated():
    pnp, _, _ = make_pnp(connected=True, homed=True)

    with pytest.raises(NotCalibratedError):
        pnp.move(1, 2)


def test_move():
    pnp, machineio, _ = make_pnp(connected=True, homed=True, xy_offset=Vec2D(-1, 1))

    result = pnp.move(100, 100)

    assert result == Vec2D(100, 100)

    state = pnp.state()
    assert state.head_location == result
    assert state.nozzles["left"].location.xy == result + pnp.config.nozzle_offsets["left"]
    assert state.nozzles["right"].location.xy == result + pnp.config.nozzle_offsets["right"]

    events = iter(machineio.events)
    assert next(events).action == "move_safe_z"
    assert next(events) == MachineIOStub.Event("move_xy", dict(x=100 - 1, y=100 + 1))
    assert next(events).action == "finish_moves"


def test_move_nozzle_invalid_nozzle():
    pnp, _, _ = make_pnp(connected=True, homed=True, xy_offset=Vec2D(0, 0))

    with pytest.raises(InvalidNozzleError):
        pnp.move_nozzle("invalid", 0, 0)


def test_move_nozzle():
    pnp, _, _ = make_pnp(connected=True, homed=True, xy_offset=Vec2D(0, 0))

    result = pnp.move_nozzle("left", 100, 100)

    assert result == Vec2D(100, 100)

    state = pnp.state()
    assert state.head_location == result - pnp.config.nozzle_offsets["left"]
    assert state.nozzles["left"].location.is_close(result)


def test_move_nozzle_z():
    pnp, machineio, _ = make_pnp(connected=True, homed=True, xy_offset=Vec2D(0, 0))

    result = pnp.move_nozzle_z("left", 42)

    assert result == 42

    state = pnp.state()
    assert state.nozzles["left"].location.z == result

    events = iter(machineio.events)
    assert next(events).action == "move_nozzle_z"
    assert next(events).action == "finish_moves"


def test_rotate_nozzle():
    pnp, machineio, _ = make_pnp(connected=True, homed=True, xy_offset=Vec2D(0, 0))

    result = pnp.rotate_nozzle("left", 180)

    assert result.degrees == 180

    state = pnp.state()
    assert state.nozzles["left"].rotation.degrees == 180

    events = iter(machineio.events)
    assert next(events).action == "move_nozzle_r"
    assert next(events).action == "finish_moves"


def test_home_not_connected():
    pnp, _, _ = make_pnp(connected=False)

    with pytest.raises(NotConnectedError):
        pnp.home()


def test_home():
    pnp, machineio, _ = make_pnp(connected=True)

    pnp.home()

    state = pnp.state()
    assert state.homed
    assert not state.xy_calibrated
    assert state.xy_offset == Vec2D(0, 0)
    assert state.head_location == Vec2D(0, 0)

    events = iter(machineio.events)
    assert next(events).action == "set_movement_speed"
    assert next(events).action == "home_xy"
    assert next(events).action == "home_z"
    assert next(events).action == "move_safe_z"
    assert next(events).action == "finish_moves"


def test_pick_already_has_part():
    pnp, _, _ = make_pnp(connected=True, homed=True, xy_offset=Vec2D(0, 0))
    pnp.state().nozzles["left"].has_part = True

    with pytest.raises(NozzleAlreadyHasPartError):
        pnp.pick("left", 100, 100, 10)


def test_pick():
    pnp, machineio, _ = make_pnp(connected=True, homed=True, xy_offset=Vec2D(-1, 1))

    pnp.pick("left", 100, 100, 10)

    state = pnp.state()
    assert state.nozzles["left"].has_part
    assert state.nozzles["left"].location.is_close((100, 100, 10))

    events = iter(machineio.events)
    # Reset rotation
    assert next(events).action == "move_nozzle_r"
    assert next(events).action == "finish_moves"
    # Move to safe z, then move to the pick location
    assert next(events).action == "move_safe_z"
    assert next(events).action == "move_xy"
    assert next(events).action == "finish_moves"
    # Lower the nozzle and enable the vacuum
    assert next(events).action == "move_nozzle_z"
    assert next(events).action == "finish_moves"
    assert next(events).action == "enable_vacuum"
    # Pick up the nozzle
    assert next(events).action == "move_safe_z"
    assert next(events).action == "move_xy"
    assert next(events).action == "finish_moves"


def test_place_no_part():
    pnp, _, _ = make_pnp(connected=True, homed=True, xy_offset=Vec2D(0, 0))

    with pytest.raises(NozzleDoesntHavePartError):
        pnp.place("left", 100, 100, 10, 0)


def test_place():
    pnp, machineio, _ = make_pnp(connected=True, homed=True, xy_offset=Vec2D(0, 0))
    pnp.state().nozzles["left"].has_part = True

    pnp.place("left", 100, 100, 10, 180)

    state = pnp.state()
    assert not state.nozzles["left"].has_part
    assert state.nozzles["left"].location.is_close((100, 100, 10))
    assert state.nozzles["left"].rotation.degrees == 0

    events = iter(machineio.events)
    # Rotate to destination
    assert next(events).action == "move_nozzle_r"
    assert next(events).action == "finish_moves"
    # Move to safe z, then move to the place location
    assert next(events).action == "move_safe_z"
    assert next(events).action == "move_xy"
    assert next(events).action == "finish_moves"
    # Lower the nozzle and disable the vacuum
    assert next(events).action == "move_nozzle_z"
    assert next(events).action == "finish_moves"
    assert next(events).action == "disable_vacuum"
    # Pick up the nozzle, reset rotation
    assert next(events).action == "move_safe_z"
    assert next(events).action == "move_xy"
    assert next(events).action == "finish_moves"
    assert next(events).action == "move_nozzle_r"
    assert next(events).action == "finish_moves"
