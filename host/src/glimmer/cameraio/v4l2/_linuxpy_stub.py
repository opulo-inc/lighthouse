# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import enum
from dataclasses import dataclass
from types import ModuleType


class ControlID(enum.IntEnum):
    BASE = 0x980900
    BRIGHTNESS = BASE + 0
    CONTRAST = BASE + 1
    SATURATION = BASE + 2
    HUE = BASE + 3
    AUTO_WHITE_BALANCE = BASE + 12
    GAMMA = BASE + 16
    GAIN = BASE + 19
    POWER_LINE_FREQUENCY = BASE + 24
    WHITE_BALANCE_TEMPERATURE = BASE + 26
    SHARPNESS = BASE + 27
    BACKLIGHT_COMPENSATION = BASE + 28
    CAMERA_CLASS_BASE = 0x009A0900
    EXPOSURE_AUTO = CAMERA_CLASS_BASE + 1
    EXPOSURE_ABSOLUTE = CAMERA_CLASS_BASE + 2
    EXPOSURE_AUTO_PRIORITY = CAMERA_CLASS_BASE + 3


class Controls:
    pass


class BaseControl:
    pass


class Control:
    pass


@dataclass
class Device:
    name: str


v4l2 = ModuleType(
    name="v4l2",
)
v4l2.__dict__.update(globals())


class v4l2_query_ext_ctrl:  # noqa: N801
    pass
