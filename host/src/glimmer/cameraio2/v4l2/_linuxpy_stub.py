# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import enum
from types import ModuleType


class ControlFlag(enum.IntFlag):
    DISABLED = 0x1
    GRABBED = 0x2
    READ_ONLY = 0x4
    UPDATE = 0x8
    INACTIVE = 0x10
    SLIDER = 0x20
    WRITE_ONLY = 0x40
    VOLATILE = 0x80
    HAS_PAYLOAD = 0x100
    EXECUTE_ON_WRITE = 0x200
    MODIFY_LAYOUT = 0x400
    DYNAMIC_ARRAY = 0x800
    NEXT_CTRL = 0x80000000
    NEXT_COMPOUND = 0x40000000


class ControlID(enum.IntEnum):
    BASE = 0x980900
    BRIGHTNESS = BASE + 0
    CONTRAST = BASE + 1
    SATURATION = BASE + 2
    HUE = BASE + 3
    AUDIO_VOLUME = BASE + 5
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


class BaseMonoControl(BaseControl):
    pass


class BaseNumericControl(BaseMonoControl):
    pass


class BooleanControl(BaseMonoControl):
    pass


class MenuControl(BaseMonoControl):
    pass


class Device:
    pass


def set_controls_values(device, values) -> None:
    raise NotImplementedError


v4l2 = ModuleType(
    name="v4l2",
)
v4l2.__dict__.update(globals())


class v4l2_query_ext_ctrl:  # noqa: N801
    pass
