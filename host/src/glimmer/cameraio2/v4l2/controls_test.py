# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import errno
from collections.abc import Sequence
from dataclasses import dataclass, field

import pytest

from glimmer.cameraio2.model import controls as m
from glimmer.common.result import is_err, is_err_type, is_ok

from . import _linuxpy
from .controls import read_controls, write_controls
from .errors import ControlNotFoundError, ControlValueError, DeviceError

# NOTE: Since much of linuxpy isn't importable on macOS and since we don't have access to real devices in CI, this
# mocks/stubs a bunch of stuff. The tests are really just validating conversion and error handling logic, which is
# useful, but notably doesn't help if we're using v4l2 incorrectly.


@dataclass
class IntegerControlStub:
    id: int
    config_name: str
    name: str
    flags: int
    value: int
    default: int
    minimum: int
    maximum: int
    step: int


@dataclass
class BooleanControlStub:
    id: int
    config_name: str
    name: str
    flags: int
    value: bool
    default: bool


@dataclass
class MenuControlStub:
    id: int
    config_name: str
    name: str
    flags: int
    value: int
    default: int
    data: dict[int, str]


# These are based on the actual values returned by v4l2 for our pre-v4 ELP cameras.
EXAMPLE_CONTROLS = (
    IntegerControlStub(
        id=_linuxpy.v4l2.ControlID.BRIGHTNESS,
        config_name="brightness",
        name="Brightness",
        minimum=-128,
        maximum=127,
        step=1,
        default=0,
        value=0,
        flags=0,
    ),
    IntegerControlStub(
        id=_linuxpy.v4l2.ControlID.CONTRAST,
        config_name="contrast",
        name="Contrast",
        minimum=0,
        maximum=255,
        step=1,
        default=128,
        value=128,
        flags=0,
    ),
    IntegerControlStub(
        id=_linuxpy.v4l2.ControlID.SATURATION,
        config_name="saturation",
        name="Saturation",
        minimum=1,
        maximum=128,
        step=1,
        default=64,
        value=64,
        flags=0,
    ),
    IntegerControlStub(
        id=_linuxpy.v4l2.ControlID.HUE,
        config_name="hue",
        name="Hue",
        minimum=-40,
        maximum=40,
        step=1,
        default=0,
        value=0,
        flags=0,
    ),
    BooleanControlStub(
        id=_linuxpy.v4l2.ControlID.AUTO_WHITE_BALANCE,
        config_name="white_balance_automatic",
        name="White Balance, Automatic",
        default=True,
        value=True,
        flags=0,
    ),
    IntegerControlStub(
        id=_linuxpy.v4l2.ControlID.GAMMA,
        config_name="gamma",
        name="Gamma",
        minimum=72,
        maximum=500,
        step=1,
        default=100,
        value=100,
        flags=0,
    ),
    IntegerControlStub(
        id=_linuxpy.v4l2.ControlID.GAIN,
        config_name="gain",
        name="Gain",
        minimum=0,
        maximum=100,
        step=1,
        default=0,
        value=0,
        flags=0,
    ),
    MenuControlStub(
        id=_linuxpy.v4l2.ControlID.POWER_LINE_FREQUENCY,
        config_name="power_line_frequency",
        name="Power Line Frequency",
        default=1,
        value=1,
        flags=0,
        data={0: "Disabled", 1: "50 Hz", 2: "60 Hz"},
    ),
    IntegerControlStub(
        id=_linuxpy.v4l2.ControlID.WHITE_BALANCE_TEMPERATURE,
        config_name="white_balance_temperature",
        name="White Balance Temperature",
        minimum=2800,
        maximum=6500,
        step=1,
        default=4600,
        value=4600,
        flags=_linuxpy.v4l2.ControlFlag.INACTIVE,
    ),
    IntegerControlStub(
        id=_linuxpy.v4l2.ControlID.SHARPNESS,
        config_name="sharpness",
        name="Sharpness",
        minimum=0,
        maximum=6,
        step=1,
        default=3,
        value=3,
        flags=0,
    ),
    IntegerControlStub(
        id=_linuxpy.v4l2.ControlID.BACKLIGHT_COMPENSATION,
        config_name="backlight_compensation",
        name="Backlight Compensation",
        minimum=0,
        maximum=2,
        step=1,
        default=1,
        value=1,
        flags=0,
    ),
    MenuControlStub(
        id=_linuxpy.v4l2.ControlID.EXPOSURE_AUTO,
        config_name="auto_exposure",
        name="Auto Exposure",
        default=3,
        value=3,
        flags=0,
        data={1: "Manual Mode", 3: "Aperture Priority Mode"},
    ),
    IntegerControlStub(
        id=_linuxpy.v4l2.ControlID.EXPOSURE_ABSOLUTE,
        config_name="exposure_time_absolute",
        name="Exposure Time, Absolute",
        minimum=1,
        maximum=5000,
        step=1,
        default=625,
        value=625,
        flags=_linuxpy.v4l2.ControlFlag.INACTIVE,
    ),
    BooleanControlStub(
        id=_linuxpy.v4l2.ControlID.EXPOSURE_AUTO_PRIORITY,
        config_name="exposure_dynamic_framerate",
        name="Exposure, Dynamic Framerate",
        default=False,
        value=True,
        flags=0,
    ),
)


@dataclass
class v4l2_query_ext_ctrl_stub:  # noqa: N801
    id: int
    flags: int = 0


@dataclass
class InfoStub:
    controls: Sequence[v4l2_query_ext_ctrl_stub] = field(
        default=tuple(v4l2_query_ext_ctrl_stub(id=control.id) for control in EXAMPLE_CONTROLS)
    )


@dataclass
class DeviceStub:
    filename: str

    info: InfoStub = field(default_factory=InfoStub)

    @property
    def controls(self):
        return {control.id: control for control in EXAMPLE_CONTROLS}

    def __enter__(self) -> DeviceStub:
        return self

    def __exit__(self, exc_type, exc, tb):
        pass


@pytest.fixture(autouse=True)
def monkeypatch_control_classes(monkeypatch: pytest.MonkeyPatch):
    # These mocks have to be applied to the classes used in `_convert_control`.
    monkeypatch.setattr(_linuxpy.v4l2, "BaseNumericControl", IntegerControlStub)
    monkeypatch.setattr(_linuxpy.v4l2, "MenuControl", MenuControlStub)
    monkeypatch.setattr(_linuxpy.v4l2, "BooleanControl", BooleanControlStub)


def test_read_controls(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(_linuxpy.v4l2, "Device", DeviceStub)

    result = read_controls("/dev/stub")

    assert is_ok(result)

    controls = {c.name: c for c in result.value}

    # Just spot check a couple of controls to make sure the conversion is working as expected.
    brightness = controls["brightness"]
    assert isinstance(brightness, m.IntControl)
    assert brightness.id == _linuxpy.v4l2.ControlID.BRIGHTNESS
    assert brightness.name == "brightness"
    assert brightness.description == "Brightness"
    assert brightness.value == 0
    assert brightness.default == 0
    assert brightness.min == -128
    assert brightness.max == 127
    assert brightness.step == 1

    white_balance_temp = controls["white_balance_temperature"]
    assert isinstance(white_balance_temp, m.IntControl)
    assert white_balance_temp.id == _linuxpy.v4l2.ControlID.WHITE_BALANCE_TEMPERATURE
    assert white_balance_temp.name == "white_balance_temperature"
    assert white_balance_temp.flags.is_inactive

    power_line = controls["power_line_frequency"]
    assert isinstance(power_line, m.MenuControl)
    assert power_line.id == _linuxpy.v4l2.ControlID.POWER_LINE_FREQUENCY
    assert power_line.name == "power_line_frequency"
    assert power_line.description == "Power Line Frequency"
    assert power_line.value == 1
    assert power_line.default == 1
    assert power_line.options == {0: "Disabled", 1: "50 Hz", 2: "60 Hz"}

    auto_wb = controls["white_balance_automatic"]
    assert isinstance(auto_wb, m.BoolControl)
    assert auto_wb.id == _linuxpy.v4l2.ControlID.AUTO_WHITE_BALANCE
    assert auto_wb.name == "white_balance_automatic"
    assert auto_wb.description == "White Balance, Automatic"
    assert auto_wb.value is True
    assert auto_wb.default is True


def test_read_controls_device_error(monkeypatch: pytest.MonkeyPatch):
    def DeviceStub(filename: str):  # noqa: N802
        raise OSError(errno.EDEVERR, "mock error")

    monkeypatch.setattr(_linuxpy.v4l2, "Device", DeviceStub)

    result = read_controls("/dev/stub")

    assert is_err(result)
    assert isinstance(result.error, DeviceError)
    assert "/dev/stub: unable to read controls: mock error" in str(result.error)


def test_write_controls(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(_linuxpy.v4l2, "Device", DeviceStub)
    monkeypatch.setattr(_linuxpy.v4l2, "set_controls_values", lambda device, controls: None)

    result = write_controls("/dev/stub", {_linuxpy.v4l2.ControlID.BRIGHTNESS: 50})

    assert is_ok(result)


def test_write_controls_not_found(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(_linuxpy.v4l2, "Device", DeviceStub)

    result = write_controls("/dev/stub", {_linuxpy.v4l2.ControlID.AUDIO_VOLUME: 50})

    assert is_err_type(result, ControlNotFoundError)


def test_write_controls_invalid(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(_linuxpy.v4l2, "Device", DeviceStub)

    def set_controls_values(device, controls):
        raise OSError(errno.EINVAL, "invalid argument")

    monkeypatch.setattr(_linuxpy.v4l2, "set_controls_values", set_controls_values)

    result = write_controls("/dev/stub", {_linuxpy.v4l2.ControlID.BRIGHTNESS: 50})

    assert is_err_type(result, ControlValueError)
