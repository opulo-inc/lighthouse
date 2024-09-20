# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Literal, Self

import pydantic


class ControlInfo(pydantic.BaseModel):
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


type ControlsInfoMap = dict[str, ControlInfo]


class ControlValues(pydantic.BaseModel):
    # See: https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/ext-ctrls-camera.html
    # These are user-friendly values, and must be mapped to low-level v4l2 values.

    auto_white_balance: bool | None = None
    auto_exposure: bool | None = None
    backlight_compensation: int | None = None
    brightness: int | None = None
    contrast: int | None = None
    exposure_dynamtic_framerate: bool | None = None
    exposure_time_absolute: int | None = None
    gain: int | None = None
    gamma: int | None = None
    hue: int | None = None
    power_line_frequency: Literal[False] | Literal[50] | Literal[60] | None = None
    saturation: int | None = None
    sharpness: int | None = None
    white_balance_temperature: int | None = None

    other: dict[str, int | bool | None] = pydantic.Field(default_factory=dict)

    @classmethod
    def from_v4l2(cls, controls_values: dict[str, int | bool | None]) -> Self:
        result = cls()
        for name, value in controls_values.items():
            match name:
                case "power_line_frequency":
                    result.power_line_frequency = {0: False, 1: 50, 2: 60, None: None}.get(value)
                case "auto_exposure":
                    result.auto_exposure = {0: True, 1: False, 2: False, 3: True, None: None}.get(value)
                case str():
                    if name in result.model_fields:
                        setattr(result, name, value)
                    else:
                        result.other[name] = value

        return result

    def to_v4l2(self) -> dict[str, int]:
        # Order is important here, so don't change the order of these things without some care!
        result: dict[str, int | None] = {}

        result["power_line_frequency"] = {False: 0, 50: 1, 60: 2, None: None}.get(self.power_line_frequency, None)
        result["auto_exposure"] = {True: 0, False: 1, None: None}.get(self.auto_exposure)
        result["exposure_time_absolute"] = self.exposure_time_absolute
        result["exposure_dynamic_framerate"] = self.exposure_dynamtic_framerate
        result["white_balance_automatic"] = self.auto_white_balance
        result["white_balance_temperature"] = self.white_balance_temperature
        result["backlight_compensation"] = self.backlight_compensation
        result["brightness"] = self.brightness
        result["contrast"] = self.contrast
        result["saturation"] = self.saturation
        result["hue"] = self.hue
        result["gamma"] = self.gamma
        result["gain"] = self.gain
        result["sharpness"] = self.sharpness

        return {k: v for k, v in result.items() if v is not None}


class ControlError(Exception):
    @classmethod
    def wrap(cls, msg: str, other: Exception) -> Self:
        err = cls(f"{msg}: {other}")
        err.__cause__ = other
        return err
