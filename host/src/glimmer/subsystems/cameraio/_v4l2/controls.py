# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Helpers for working with v4l2 user controls.

See: https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/ext-ctrls-camera.html
"""

import errno

import linuxpy.video.device as v4l2
from linuxpy.video.raw import v4l2_query_ext_ctrl
from rich import print
from rich.pretty import Pretty
from rich.table import Column, Table
from rich.text import Text

from glimmer.common import logging
from glimmer.common.result import Err, Ok, Result, is_err

from .types import ControlInfo, ControlValues, V4L2Error

_log = logging.bind(prefix="v4l2")


def list_device_controls(path: str) -> Result[list[ControlInfo], V4L2Error]:
    result = []

    camera = v4l2.Device(path)

    try:
        with camera:
            assert camera.controls is not None
            raw_controls = list(camera.controls.values())

            for raw_control in raw_controls:
                info = _v4l2_control_to_control_info(raw_control)
                result.append(info)
    except OSError as err:
        return Err(V4L2Error.wrap(f"couldn't read controls for {path}", err))

    return Ok(result)


def read_device_controls(path: str) -> Result[ControlValues, V4L2Error]:
    result = list_device_controls(path)
    if is_err(result):
        return result

    controls = result.unwrap()
    values = _control_values_from_control_info_map(controls)

    return Ok(values)


def write_device_controls(path: str, values: ControlValues) -> Result[ControlValues, V4L2Error]:
    """Writes control values to the given device.

    Note: Due to how the underlying v4l2 API works, it's possible that specified values aren't completely applied or
    are applied differently. To help with this, we read back to the control values and return them, so users of this
    API can check the values and re-apply if needed.
    """
    result = list_device_controls(path)
    if is_err(result):
        return result

    controls = result.unwrap()
    v4l2_values = _v4l2_values_from_control_values(controls, values)

    camera = v4l2.Device(path)

    try:
        with camera:
            writer = _ControlWriter(camera)

            for k, v in v4l2_values.items():
                writer.write(k, v)
    except OSError as err:
        return Err(V4L2Error.wrap("couldn't set controls for {path}", err))

    return read_device_controls(path)


#
# Internals
#


def _v4l2_control_to_control_info(control: v4l2.BaseControl) -> ControlInfo:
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
            info.type = "number"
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


def _control_info_list_to_map(controls: list[ControlInfo]):
    return {c.id: c for c in controls}


def _control_values_from_control_info_map(controls: list[ControlInfo]) -> ControlValues:
    result = ControlValues()

    for control in controls:
        match control.id:
            case v4l2.ControlID.EXPOSURE_AUTO:
                match control.value:
                    case 0:
                        result.auto_exposure = True
                    case 1:
                        result.auto_exposure = False
                    case 2:
                        result.auto_exposure = False
                    case 3:
                        result.auto_exposure = True
                    case _:
                        result.auto_exposure = None
            case v4l2.ControlID.BACKLIGHT_COMPENSATION:
                result.backlight_compensation = bool(control.value)
            case v4l2.ControlID.BRIGHTNESS:
                result.brightness = control.value
            case v4l2.ControlID.CONTRAST:
                result.contrast = control.value
            case v4l2.ControlID.EXPOSURE_AUTO_PRIORITY:
                result.exposure_dynamic_framerate = bool(control.value)
            case v4l2.ControlID.EXPOSURE_ABSOLUTE:
                result.exposure_time_absolute = control.value
            case v4l2.ControlID.GAIN:
                result.gain = control.value
            case v4l2.ControlID.GAMMA:
                result.gamma = control.value
            case v4l2.ControlID.HUE:
                result.hue = control.value
            case v4l2.ControlID.POWER_LINE_FREQUENCY:
                match control.value:
                    case 0:
                        result.power_line_frequency = False
                    case 1:
                        result.power_line_frequency = 50
                    case 2:
                        result.power_line_frequency = 60
                    case _:
                        result.power_line_frequency = None
            case v4l2.ControlID.SATURATION:
                result.saturation = control.value
            case v4l2.ControlID.SHARPNESS:
                result.sharpness = control.value
            case v4l2.ControlID.WHITE_BALANCE_TEMPERATURE:
                result.white_balance_temperature = control.value
            case v4l2.ControlID.AUTO_WHITE_BALANCE:
                result.auto_white_balance = bool(control.value)
            case _:
                result.other[control.name] = control.value

    return result


def _v4l2_values_from_control_values(controls: list[ControlInfo], values: ControlValues) -> dict[str | int, int | None]:
    # NOTE: The order controls are applied is important here, so don't change the order without some care!!!
    controls_map = _control_info_list_to_map(controls)
    result: dict[str | int, int | None] = {}

    # During testing, the ELP cameras used on Lumen machines before V4 have a very odd behavior is power line frequency
    # is set after other items, so change it first!
    result[v4l2.ControlID.POWER_LINE_FREQUENCY] = {False: 0, 50: 1, 60: 2, None: None}.get(
        values.power_line_frequency, None
    )

    # Auto exposure is special and depends on which exposure modes are supported. V4L2 has four options:
    # 0 = Automatic exposure time, automatic iris aperture,
    # 1 = Manual exposure time, manual iris.
    # 2 = Manual exposure time, auto iris.
    # 3 = Auto exposure time, manual iris.
    # For our purposes, modes 0 and 3 are "auto exposure" modes, while modes 1 and 2 are "manual exposure" modes.
    # See: https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/ext-ctrls-camera.html
    ae_control = controls_map.get(v4l2.ControlID.EXPOSURE_AUTO, None)
    if ae_control is not None and ae_control.options is not None:
        supported_ae_modes = set(ae_control.options.keys())

        if values.auto_exposure:
            result[v4l2.ControlID.EXPOSURE_AUTO] = 0 if 0 in supported_ae_modes else 3
        else:
            result[v4l2.ControlID.EXPOSURE_AUTO] = 1 if 1 in supported_ae_modes else 2

    if values.auto_exposure is False:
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


class _ControlWriter:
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

        controls_by_id: dict[int, v4l2_query_ext_ctrl] = {c.id: c for c in device.info.controls}
        controls_by_name: dict[str, v4l2_query_ext_ctrl] = {
            c.config_name: controls_by_id[c.id] for c in device.controls.values()
        }
        self.controls: dict[int | str, v4l2_query_ext_ctrl] = controls_by_id | controls_by_name

    def write(self, name_or_id: int | str, value: int | None) -> bool:
        if value is None:
            return False

        control = self.controls.get(name_or_id, None)

        if control is None:
            return False

        try:
            control_name = v4l2.ControlID(control.id).name.lower()
        except ValueError:
            control_name = control.name.decode("utf-8")

        try:
            v4l2.set_controls_values(self.device, [(control, value)])
            _log.debug("set control", device={self.device_name}, **{control_name: value})

        except OSError as err:
            if err.errno == errno.EINVAL:
                _log.warning(f"couldn't set {self.device_name} control {control_name} to {value}, invalid argument")
                return False
            if err.errno == errno.EACCES:
                _log.warning(f"couldn't set {self.device_name} ontrol {control_name} to {value}, not writeable?")
                return False

            raise

        return True


#
# Test program
#


def _main():
    from .devices import list_devices

    devices = list_devices()

    for device in devices:
        controls = list_device_controls(device.path).unwrap()
        print()
        _print_control_info_map(controls, title=f"Controls for [bold cyan]{device.name}[/] [dim]({device.path})[/dim]")


def _print_control_info_map(controls: list[ControlInfo], title: str = "Controls"):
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

    for control in controls:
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

    print(table)


if __name__ == "__main__":
    _main()
