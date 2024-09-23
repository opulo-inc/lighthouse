# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Low-level wrapping over v4l2 / linuxpy.video

See:
- https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/control.html
- https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/ext-ctrls-camera.html
"""

import errno
from enum import IntEnum

import linuxpy.video.device as v4l2
from linuxpy.video.raw import v4l2_query_ext_ctrl
from rich.pretty import Pretty
from rich.table import Column, Table
from rich.text import Text

from glimmer.common import logging

from .types import AutoExposureMode, ControlID, ControlInfo, Controls, ControlValues

_log = logging.bind(prefix="v4l2")


class CommonControlIDs(IntEnum):
    power_line_frequency = v4l2.ControlID.POWER_LINE_FREQUENCY
    auto_exposure_mode = v4l2.ControlID.EXPOSURE_AUTO
    exposure_time = v4l2.ControlID.EXPOSURE_ABSOLUTE
    exposure_dynamic_framerate = v4l2.ControlID.EXPOSURE_AUTO_PRIORITY
    auto_white_balance = v4l2.ControlID.AUTO_WHITE_BALANCE
    white_balance_temperature = v4l2.ControlID.WHITE_BALANCE_TEMPERATURE
    backlight_compensation = v4l2.ControlID.BACKLIGHT_COMPENSATION
    brightness = v4l2.ControlID.BRIGHTNESS
    contrast = v4l2.ControlID.CONTRAST
    gain = v4l2.ControlID.GAIN
    gamma = v4l2.ControlID.GAMMA
    hue = v4l2.ControlID.HUE
    saturation = v4l2.ControlID.SATURATION
    sharpness = v4l2.ControlID.SHARPNESS


def v4l2_controls_to_controls(controls: v4l2.Controls) -> Controls:
    result_kwargs = {}
    other = {}

    for control in controls.values():
        control_info = v4l2_control_to_control_info(control)

        if control.id in CommonControlIDs:
            result_kwargs[CommonControlIDs(control.id).name] = control_info
        else:
            other[control_info.id] = control_info

    return Controls(**result_kwargs, other=other)


def v4l2_control_to_control_info(control: v4l2.BaseControl) -> ControlInfo:
    # Note: the device must be open in order to read the control values and defaults.

    info = ControlInfo(
        id=control.id,
        name=control.config_name,
        description=control.name,
        writeable=control.is_writeable,
        value=getattr(control, "value", None),
        default=getattr(control, "default", None),
    )

    match control:
        case v4l2.BaseNumericControl():
            info.type = "int"
            info.min = control.minimum
            info.max = control.maximum
            info.step = control.step
        case v4l2.BooleanControl():
            info.type = "bool"
        case v4l2.MenuControl():
            info.type = "menu"
            info.options = control.data
        case _:
            _log.warning("unknown control type", control=control)

    return info


def v4l2_values_from_control_values(values: ControlValues) -> dict[ControlID, int | None]:
    # NOTE: The order controls are applied is important here, so don't change the order without some care!!!
    result: dict[ControlID, int | None] = {}

    # During testing, the ELP cameras used on Lumen machines before V4 have a very odd behavior is power line frequency
    # is set after other items, so change it first!
    result[v4l2.ControlID.POWER_LINE_FREQUENCY] = values.power_line_frequency

    # Auto exposure mode needs to be set before we try setting the exposure time.
    result[v4l2.ControlID.EXPOSURE_AUTO] = values.auto_exposure_mode

    if values.auto_exposure_mode in (AutoExposureMode.manual, AutoExposureMode.aperture_priority):
        # Only try to write this if we're in manual exposure mode, as otherwise it will fail.
        result[v4l2.ControlID.EXPOSURE_ABSOLUTE] = values.exposure_time_absolute
        result[v4l2.ControlID.EXPOSURE_AUTO_PRIORITY] = values.exposure_dynamic_framerate

    result[v4l2.ControlID.AUTO_WHITE_BALANCE] = values.auto_white_balance
    if values.auto_white_balance is False:
        # Same here, don't try to write it if it's definitely going to fail.
        result[v4l2.ControlID.WHITE_BALANCE_TEMPERATURE] = values.white_balance_temperature

    result[v4l2.ControlID.BACKLIGHT_COMPENSATION] = values.backlight_compensation
    result[v4l2.ControlID.BRIGHTNESS] = values.brightness
    result[v4l2.ControlID.CONTRAST] = values.contrast
    result[v4l2.ControlID.SATURATION] = values.saturation
    result[v4l2.ControlID.HUE] = values.hue
    result[v4l2.ControlID.GAMMA] = values.gamma
    result[v4l2.ControlID.GAIN] = values.gain
    result[v4l2.ControlID.SHARPNESS] = values.sharpness

    for k, v in values.other.items():
        if v is None:
            continue
        result[k] = int(v)

    return result


class ControlWriter:
    """Helper for writing controls

    This uses `set_controls_values()` directly since linuxpy doesn't handle refreshing control flags automatically,
    which can lead to it thinking that a control isn't writeable even if it is. For example, enabling manual
    exposure allows the `exposure_time_absolute` control to be writeable, but linuxpy won't notice that.
    """

    def __init__(self, device: v4l2.Device):
        super().__init__()
        self.device = device

        assert device.info is not None
        assert device.controls is not None

        self.device_name = str(device.filename)

        self.controls: dict[int, v4l2_query_ext_ctrl] = {c.id: c for c in device.info.controls}

    def write(self, control_id: ControlID, value: int | None) -> bool:
        if value is None:
            return False

        control = self.controls.get(control_id, None)

        if control is None:
            return False

        try:
            control_name = v4l2.ControlID(control.id).name.lower()
        except ValueError:
            control_name = control.name.decode("utf-8")

        try:
            v4l2.set_controls_values(self.device, [(control, value)])
            _log.debug("set control", device=self.device_name, **{control_name: value})

        except OSError as err:
            match err.errno:
                case errno.EINVAL:
                    _log.warning(
                        "couldn't set control, invalid argument", device=self.device_name, **{control_name: value}
                    )
                case errno.EACCES:
                    _log.warning(
                        "couldn't set control, not writeable", device=self.device_name, **{control_name: value}
                    )
                case _:
                    raise
            return False

        return True


def controls_to_rich_table(controls: Controls, title: str = "Controls"):
    table = Table(
        "name / description",
        "type",
        Column("value", justify="right"),
        Column("default", justify="right"),
        Column("writeable", justify="right"),
        Column("min", justify="right"),
        Column("max", justify="right"),
        Column("step", justify="right"),
        "options",
        title=title,
        leading=1,
    )

    for control in controls.items():
        if control.options:
            options = Text.from_markup("\n".join(f"[dim]{k}:[/] {v}" for k, v in control.options.items()))
        else:
            options = Pretty(None)

        table.add_row(
            f"{control.name}\n[dim]{control.description}[/]",
            control.type,
            Pretty(control.value),
            Pretty(control.default),
            Pretty(control.writeable),
            Pretty(control.min),
            Pretty(control.max),
            Pretty(control.step),
            options,
        )

    return table
