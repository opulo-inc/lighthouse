# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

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


class ControlInfos(pydantic.BaseModel):
    """Condensed, user-friendly representation of camera controls.

    The most common & relevant controls are listed out here, additional controls are are stored in the `other` dict.
    """

    auto_exposure: ControlInfo | None = None
    exposure_dynamic_framerate: ControlInfo | None = None
    exposure_time_absolute: ControlInfo | None = None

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

    other: dict[str, ControlInfo] = pydantic.Field(default_factory=dict)

    def items(self):
        items = [
            self.auto_exposure,
            self.exposure_dynamic_framerate,
            self.exposure_time_absolute,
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

    id: int
    name: str
    description: str = ""
    writeable: bool = False
    value: bool | int | None = None
    default: bool | int | None = None
    type: Literal["unknown", "number", "bool", "menu"] = "unknown"

    # Applicable to number controls & menu controls
    min: int | None = None
    max: int | None = None
    step: int | None = None

    # Applicable to menu controls
    options: dict[int, str] | None = None


class ControlValues(pydantic.BaseModel):
    """Condensed, user-friendly representation of the settings for camera controls.

    The most common & relevant controls are listed out here, additional controls are are stored in the `other` dict.
    """

    auto_exposure: bool | None = None
    exposure_dynamic_framerate: bool | None = None
    exposure_time_absolute: int | None = None

    auto_white_balance: bool | None = None
    white_balance_temperature: int | None = None

    backlight_compensation: int | None = None
    power_line_frequency: Literal[False] | Literal[50] | Literal[60] | None = None

    brightness: int | None = None
    contrast: int | None = None
    gain: int | None = None
    gamma: int | None = None
    hue: int | None = None
    saturation: int | None = None
    sharpness: int | None = None

    other: dict[str, int | bool | None] = pydantic.Field(default_factory=dict)


class V4L2Error(Exception):
    @classmethod
    def wrap(cls, msg: str, other: Exception) -> Self:
        err = cls(f"{msg}: {other}")
        err.__cause__ = other
        return err
