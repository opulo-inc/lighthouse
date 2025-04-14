# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.cameraio import CameraIOStub
from glimmer.common.geometry import Vec2D
from glimmer.machineio import MotionControllerStub

from .errors import (
    InvalidNozzleError,
    NotCalibratedError,
    NotConnectedError,
    NotHomedError,
    NozzleAlreadyHasPartError,
    NozzleDoesntHavePartError,
)
from .pnp import PickAndPlace


def create_pnp(*, connected: bool = False, homed: bool = False, xy_offset: Vec2D | None = None):
    motion = MotionControllerStub.create()
    cameraio = CameraIOStub()
    pnp = PickAndPlace(motion=motion, cameraio=cameraio)

    pnp.settings.pick_dwell_time = 0
    pnp.settings.place_dwell_time = 0
    pnp.settings.top_camera.settle_time = 0
    pnp.settings.bottom_camera.settle_time = 0

    if connected:
        motion.state_helper.update(connected=True)

    if homed:
        motion.state_helper.update_homed(motion.state().physical_axes)

    pnp._update_state(  # pyright: ignore[reportPrivateUsage]
        xy_calibrated=bool(xy_offset),
        xy_offset=xy_offset if xy_offset else Vec2D(0, 0),
    )

    return pnp, motion, cameraio


def test_construction_initial_state():
    pnp, _, _ = create_pnp()
    state = pnp.state()
    assert not state.connected
    assert not state.homed
    assert not state.xy_calibrated
    assert "left" in state.nozzles
    assert "right" in state.nozzles


def test_connect_disconnect():
    pnp, motion, _ = create_pnp()

    motion.state_helper.update(connected=True)

    state = pnp.state()
    assert state.connected
    assert not state.homed

    # force specific state so we can test disconnection.
    pnp._update_state(homed=True, xy_calibrated=True, xy_offset=Vec2D(-1, 2))  # pyright: ignore[reportPrivateUsage]

    motion.state_helper.update(connected=False)

    state = pnp.state()
    assert not state.connected
    assert not state.homed
    assert not state.xy_calibrated
    assert state.xy_offset == Vec2D(0, 0)


def test_uncalibrated_move_not_connected():
    pnp, _, _ = create_pnp()

    with pytest.raises(NotConnectedError):
        pnp.move_xy_uncalibrated(1, 2)


def test_uncalibrated_move_not_homed():
    pnp, _, _ = create_pnp(connected=True)

    with pytest.raises(NotHomedError):
        pnp.move_xy_uncalibrated(1, 2)


def test_uncalibrated_move():
    pnp, motion, _ = create_pnp(connected=True, homed=True)

    result = pnp.move_xy_uncalibrated(1, 2)

    assert result == Vec2D(1, 2)
    assert pnp.state().head_position == result

    events = iter(motion.events)
    assert next(events) == "safe_z"
    assert next(events) == "move"
    assert next(events) == "finish_moves"


def test_uncalibrated_move_no_safe_z():
    pnp, motion, _ = create_pnp(connected=True, homed=True)

    result = pnp.move_xy_uncalibrated(1, 2, safe_z=False)

    assert result == Vec2D(1, 2)
    assert pnp.state().head_position == result

    events = iter(motion.events)
    assert next(events) == ("move", dict(axes=dict(x=1, y=2)))
    assert next(events) == "finish_moves"


def test_move_not_calibrated():
    pnp, _, _ = create_pnp(connected=True, homed=True)

    with pytest.raises(NotCalibratedError):
        pnp.move_xy(1, 2)


def test_move():
    pnp, motion, _ = create_pnp(connected=True, homed=True, xy_offset=Vec2D(-1, 1))

    result = pnp.move_xy(100, 100)

    assert result == Vec2D(100, 100)

    state = pnp.state()
    assert state.head_position == result
    assert state.nozzles["left"].position.xy == result + pnp.settings.nozzles["left"].offset
    assert state.nozzles["right"].position.xy == result + pnp.settings.nozzles["right"].offset

    events = iter(motion.events)
    assert next(events) == "safe_z"
    assert next(events) == ("move", dict(axes=dict(x=100 - 1, y=100 + 1)))
    assert next(events) == "finish_moves"


def test_move_nozzle_invalid_nozzle():
    pnp, _, _ = create_pnp(connected=True, homed=True, xy_offset=Vec2D(0, 0))

    with pytest.raises(InvalidNozzleError):
        pnp.move_nozzle_xy("invalid", 0, 0)


def test_move_nozzle():
    pnp, _, _ = create_pnp(connected=True, homed=True, xy_offset=Vec2D(0, 0))

    result = pnp.move_nozzle_xy("left", 100, 100)

    assert result == Vec2D(100, 100)

    state = pnp.state()
    assert state.head_position == result - pnp.settings.nozzles["left"].offset
    assert state.nozzles["left"].position.is_close(result)


def test_move_nozzle_z():
    pnp, motion, _ = create_pnp(connected=True, homed=True, xy_offset=Vec2D(0, 0))

    result = pnp.move_nozzle_z("left", 42)

    assert result == 42

    state = pnp.state()
    assert state.nozzles["left"].position.z == result

    events = iter(motion.events)
    assert next(events) == ("move", dict(axes=dict(z_left=42)))
    assert next(events) == "finish_moves"


def test_rotate_nozzle():
    pnp, motion, _ = create_pnp(connected=True, homed=True, xy_offset=Vec2D(0, 0))

    result = pnp.rotate_nozzle("left", 180)

    assert result.degrees == 180

    state = pnp.state()
    assert state.nozzles["left"].rotation.degrees == 180

    events = iter(motion.events)
    assert next(events) == ("move", dict(axes=dict(r_left=180)))
    assert next(events) == "finish_moves"


def test_home_not_connected():
    pnp, _, _ = create_pnp(connected=False)

    with pytest.raises(NotConnectedError):
        pnp.home()


def test_home():
    pnp, motion, _ = create_pnp(connected=True)

    pnp.home()

    state = pnp.state()
    assert state.homed
    assert not state.xy_calibrated
    assert state.xy_offset == Vec2D(0, 0)
    assert state.head_position == Vec2D(0, 0)

    events = iter(motion.events)
    assert next(events) == ("home", dict(axes=["x", "y"]))
    assert next(events) == ("home", dict(axes=["z"]))
    assert next(events) == "safe_z"
    assert next(events) == ("move", dict(axes=dict(r_left=0, r_right=0)))
    assert next(events) == "finish_moves"


def test_pick_already_has_part():
    pnp, _, _ = create_pnp(connected=True, homed=True, xy_offset=Vec2D(0, 0))
    pnp.state().nozzles["left"].has_part = True

    with pytest.raises(NozzleAlreadyHasPartError):
        pnp.pick_part("left", 100, 100, 10)


def test_pick():
    pnp, motion, _ = create_pnp(connected=True, homed=True, xy_offset=Vec2D(-1, 1))

    pnp.pick_part("left", 100, 100, 10)

    state = pnp.state()
    assert state.nozzles["left"].has_part
    assert state.nozzles["left"].position.is_close((100, 100, 10))

    events = iter(motion.events)
    # Safe Z
    assert next(events) == "safe_z"
    assert next(events) == "finish_moves"
    # Reset rotation
    assert next(events) == ("move", dict(axes=dict(r_left=0)))
    assert next(events) == "finish_moves"
    # Move to the pick position
    assert next(events) == "move"
    assert next(events) == "finish_moves"
    # Lower the nozzle and enable the vacuum
    assert next(events) == ("move", dict(axes=dict(z_left=10)))
    assert next(events) == "finish_moves"
    assert next(events) == ("enable_vacuum", dict(which="left"))
    # Pick up the nozzle
    assert next(events) == "safe_z"
    assert next(events) == "finish_moves"


def test_place_no_part():
    pnp, _, _ = create_pnp(connected=True, homed=True, xy_offset=Vec2D(0, 0))

    with pytest.raises(NozzleDoesntHavePartError):
        pnp.place_part("left", 100, 100, 10, 0)


def test_place():
    pnp, motion, _ = create_pnp(connected=True, homed=True, xy_offset=Vec2D(0, 0))
    pnp.state().nozzles["left"].has_part = True

    pnp.place_part("left", 100, 100, 10, 180)

    state = pnp.state()
    assert not state.nozzles["left"].has_part
    assert state.nozzles["left"].position.is_close((100, 100, 10))
    assert state.nozzles["left"].rotation.degrees == 0

    events = iter(motion.events)
    # Safe Z
    assert next(events) == "safe_z"
    assert next(events) == "finish_moves"
    # Rotate to destination
    assert next(events) == ("move", dict(axes=dict(r_left=180)))
    assert next(events) == "finish_moves"
    # Move to the place position
    assert next(events) == "move"
    assert next(events) == "finish_moves"
    # Lower the nozzle and disable the vacuum
    assert next(events) == ("move", dict(axes=dict(z_left=10)))
    assert next(events) == "finish_moves"
    assert next(events) == "disable_vacuum"
    # Pick up the nozzle, reset rotation
    assert next(events) == "safe_z"
    assert next(events) == "finish_moves"
    assert next(events) == ("move", dict(axes=dict(r_left=0)))
    assert next(events) == "finish_moves"
