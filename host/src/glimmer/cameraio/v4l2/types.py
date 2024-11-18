# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from enum import IntEnum
from typing import Literal, Self

import pydantic


class DeviceInfo(pydantic.BaseModel):
    """Basic information about a v4l2 device capable of video capture."""

    path: str
    driver: str
    name: str
    formats: list[FormatInfo] = pydantic.Field(default_factory=list)


class FormatInfo(pydantic.BaseModel):
    """Information about a v4l2 video capture frame format"""

    format: str
    width: int
    height: int
    min_fps: int
    max_fps: int


class Controls(pydantic.BaseModel):
    """Condensed, user-friendly representation of camera controls.

    The most common & relevant controls are listed out here, additional controls are are stored in the `other` dict.
    """

    auto_exposure_mode: ControlInfo | None = None
    exposure_dynamic_framerate: ControlInfo | None = None
    exposure_time: ControlInfo | None = None

    auto_white_balance: ControlInfo | None = None
    white_balance_temperature: ControlInfo | None = None

    backlight_compensation: ControlInfo | None = None
    power_line_frequency: ControlInfo | None = None

    brightness: ControlInfo | None = None
    contrast: ControlInfo | None = None
    gain: ControlInfo | None = None
    gamma: ControlInfo | None = None
    hue: ControlInfo | None = None
    saturation: ControlInfo | None = None
    sharpness: ControlInfo | None = None

    other: dict[ControlID, ControlInfo] = pydantic.Field(default_factory=dict)

    def items(self):
        items = [
            self.auto_exposure_mode,
            self.exposure_dynamic_framerate,
            self.exposure_time,
            self.auto_white_balance,
            self.white_balance_temperature,
            self.backlight_compensation,
            self.power_line_frequency,
            self.brightness,
            self.contrast,
            self.gain,
            self.gamma,
            self.hue,
            self.saturation,
            self.sharpness,
        ]

        for item in items:
            if item is not None:
                yield item

        yield from self.other.values()


class ControlInfo(pydantic.BaseModel):
    """Detailed information about a camera device's user controls."""

    id: ControlID
    name: str
    description: str = ""
    writeable: bool = False
    value: bool | int | None = None
    default: bool | int | None = None
    type: Literal["unknown", "int", "bool", "menu"] = "unknown"

    # Applicable to number controls & menu controls
    min: int | None = None
    max: int | None = None
    step: int | None = None

    # Applicable to menu controls
    options: dict[int, str] | None = None


# Semantic alias
type ControlID = int


class ControlValues(pydantic.BaseModel):
    """Condensed, user-friendly representation of the *values* for camera controls.
    This makes it easier for users of this API to set the control values without having to specify the entire structure.

    The most common & relevant controls are listed out here, additional controls are are stored in the `other` dict.
    """

    auto_exposure_mode: AutoExposureMode | None = None
    exposure_dynamic_framerate: bool | None = None
    exposure_time: int | None = None

    auto_white_balance: bool | None = None
    white_balance_temperature: int | None = None

    backlight_compensation: int | None = None
    power_line_frequency: PowerLineFrequency | None = None

    brightness: int | None = None
    contrast: int | None = None
    gain: int | None = None
    gamma: int | None = None
    hue: int | None = None
    saturation: int | None = None
    sharpness: int | None = None

    other: dict[ControlID, int | bool | None] = pydantic.Field(default_factory=dict)

    @classmethod
    def from_controls(cls, controls: Controls) -> Self:
        params = {}

        for name, _ in ControlValues.model_fields.items():
            if name == "other":
                params["other"] = {k: v for k, v in controls.other.items() if v.value is not None}
                continue

            control = getattr(controls, name)
            if control is None or control.value is None:
                continue

            params[name] = control.value

        return cls(**params)

    def changed_only(self, other: ControlValues):
        result = other.model_copy()
        for name, _ in ControlValues.model_fields.items():
            if name == "other":
                for k, v in self.other.items():
                    if v == result.other.get(k, None):
                        del result.other[k]
                continue

            if getattr(self, name) == getattr(result, name):
                setattr(result, name, None)

        return result


class AutoExposureMode(IntEnum):
    """
    See: https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/ext-ctrls-camera.html#v4l2-exposure-auto-type
    """

    auto = 0
    """Automatic exposure time, automatic iris aperture."""
    manual = 1
    """Manual exposure time, manual iris."""
    shutter_priority = 2
    """Auto exposure time, manual iris."""
    aperture_priority = 3
    """Manual exposure time, manual iris."""


class PowerLineFrequency(IntEnum):
    """
    See: https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/control.html#v4l2-power-line-frequency
    """

    disabled = 0
    freq_50hz = 1
    freq_60hz = 2
    auto = 3


class V4L2Error(Exception):
    pass


class V4L2DeviceReadError(V4L2Error):
    def __init__(self, device: str, err: str | None):
        super().__init__("could not read info for {device}: {err}")


class V4L2ControlReadError(V4L2Error):
    def __init__(self, device: str, err: str | None):
        super().__init__("could not read controls for {device}: {err}")


class V4L2ControlWriteError(V4L2Error):
    def __init__(self, device: str, err: str | None):
        super().__init__("could not write controls for {device}: {err}")
