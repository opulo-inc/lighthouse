# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Helpers for working with v4l2 user controls.

See:
- https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/control.html
- https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/ext-ctrls-camera.html
"""

import errno

import linuxpy.video.device as v4l2
from linuxpy.video.raw import v4l2_query_ext_ctrl
from rich import print
from rich.pretty import Pretty
from rich.table import Column, Table
from rich.text import Text

from glimmer.common import logging
from glimmer.common.result import Err, Ok, Result

from .types import AutoExposureMode, ControlID, ControlInfo, Controls, ControlValues, V4L2Error

_log = logging.bind(prefix="v4l2")


def read_device_controls(path: str) -> Result[Controls, V4L2Error]:
    result = []

    camera = v4l2.Device(path)

    try:
        with camera:
            assert camera.controls is not None
            result = _v4l2_controls_to_controls(camera.controls)
            return Ok(result)

    except OSError as err:
        return Err(V4L2Error.wrap(f"couldn't read controls for {path}", err))


def write_device_controls(path: str, values: ControlValues) -> Result[Controls, V4L2Error]:
    """Writes control values to the given device.

    Note: Due to how the underlying v4l2 API works, it's possible that specified values aren't completely applied or
    are applied differently. To help with this, we read back to the control values and return them, so users of this
    API can check the values and re-apply if needed.
    """
    v4l2_values = _v4l2_values_from_control_values(values)

    camera = v4l2.Device(path)

    try:
        with camera:
            writer = _ControlWriter(camera)

            for k, v in v4l2_values.items():
                writer.write(k, v)
    except OSError as err:
        return Err(V4L2Error.wrap("couldn't set controls for {path}", err))

    return read_device_controls(path)


def make_example_controls() -> Controls:
    return Controls(
        power_line_frequency=ControlInfo(
            id=v4l2.ControlID.POWER_LINE_FREQUENCY,
            name="power_line_frequency",
            description="Enables a power line frequency filter to avoid flicker.",
            type="menu",
            min=0,
            max=2,
            default=1,
            value=1,
            options={0: "Disabled", 1: "50 Hz", 2: "60 Hz"},
            writeable=True,
        ),
        auto_exposure_mode=ControlInfo(
            id=v4l2.ControlID.EXPOSURE_AUTO,
            name="auto_exposure",
            description="Enables automatic adjustments of the exposure time and/or iris aperture.",
            type="menu",
            min=0,
            max=3,
            step=1,
            default=1,
            value=1,
            options={1: "Manual Mode", 3: "Aperture Priority Mode"},
            writeable=True,
        ),
        exposure_time_absolute=ControlInfo(
            id=v4l2.ControlID.EXPOSURE_ABSOLUTE,
            name="exposure_time_absolute",
            description="Determines the exposure time of the camera sensor. The exposure time is limited by the frame interval. Drivers should interpret the values as 100 µs units, where the value 1 stands for 1/10000th of a second, 10000 for 1 second and 100000 for 10 seconds.",
            type="int",
            min=1,
            max=5000,
            step=1,
            default=78,
            value=78,
            writeable=True,
        ),
        exposure_dynamic_framerate=ControlInfo(
            id=v4l2.ControlID.EXPOSURE_AUTO_PRIORITY,
            name="exposure_dynamic_framerate",
            description="When auto exposre mode is set to 'auto' or 'aperture priority', this control determines if the device may dynamically vary the frame rate. By default this feature is disabled and the frame rate must remain constant.",
            type="bool",
            default=False,
            value=False,
            writeable=True,
        ),
        auto_white_balance=ControlInfo(
            id=v4l2.ControlID.AUTO_WHITE_BALANCE,
            name="white_balance_automatic",
            description="Automatic white balance",
            type="bool",
            default=False,
            value=False,
            writeable=True,
        ),
        white_balance_temperature=ControlInfo(
            id=v4l2.ControlID.WHITE_BALANCE_TEMPERATURE,
            name="white_balance_temperature",
            description="This control specifies the white balance settings as a color temperature in Kelvin.",
            type="int",
            min=2800,
            max=6500,
            step=1,
            default=4000,
            value=4000,
            writeable=True,
        ),
        backlight_compensation=ControlInfo(
            id=v4l2.ControlID.BACKLIGHT_COMPENSATION,
            name="backlight_compensation",
            description="Adjusts the backlight compensation in a camera. The minimum value disables backlight compensation.",
            type="int",
            min=0,
            max=6,
            step=1,
            default=3,
            value=3,
            writeable=True,
        ),
        brightness=ControlInfo(
            id=v4l2.ControlID.BRIGHTNESS,
            name="brightness",
            description="Picture brightness, or more precisely, the black level.",
            type="int",
            min=-64,
            max=64,
            step=1,
            default=0,
            value=0,
            writeable=True,
        ),
        contrast=ControlInfo(
            id=v4l2.ControlID.CONTRAST,
            name="contrast",
            description="Picture contrast or luma gain.",
            type="int",
            min=0,
            max=64,
            step=1,
            default=30,
            value=30,
            writeable=True,
        ),
        saturation=ControlInfo(
            id=v4l2.ControlID.SATURATION,
            name="saturation",
            description="Picture color saturation or chroma gain.",
            type="int",
            min=0,
            max=128,
            step=1,
            default=64,
            value=64,
            writeable=True,
        ),
        hue=ControlInfo(
            id=v4l2.ControlID.HUE,
            name="hue",
            description="Hue or color balance.",
            type="int",
            min=-40,
            max=40,
            step=1,
            default=1,
            value=1,
            writeable=True,
        ),
        gamma=ControlInfo(
            id=v4l2.ControlID.GAMMA,
            name="gamma",
            description="Gamma adjust.",
            type="int",
            min=72,
            max=500,
            step=1,
            default=100,
            value=100,
            writeable=True,
        ),
        gain=ControlInfo(
            id=v4l2.ControlID.GAIN,
            name="gain",
            description="Gain control.",
            type="int",
            min=0,
            max=100,
            step=1,
            default=0,
            value=0,
            writeable=True,
        ),
        sharpness=ControlInfo(
            id=v4l2.ControlID.SHARPNESS,
            name="sharpness",
            description="Adjusts the sharpness filters in a camera. The minimum value disables the filters, higher values give a sharper picture.",
            type="int",
            min=0,
            max=6,
            step=1,
            default=3,
            value=3,
            writeable=True,
        ),
    )


#
# Internals
#


def _v4l2_controls_to_controls(controls: v4l2.Controls) -> Controls:
    result = Controls()

    for control in controls.values():
        control_info = _v4l2_control_to_control_info(control)
        match control.id:
            case v4l2.ControlID.POWER_LINE_FREQUENCY:
                result.power_line_frequency = control_info
            case v4l2.ControlID.EXPOSURE_AUTO:
                result.auto_exposure_mode = control_info
            case v4l2.ControlID.EXPOSURE_ABSOLUTE:
                result.exposure_time_absolute = control_info
            case v4l2.ControlID.EXPOSURE_AUTO_PRIORITY:
                result.exposure_dynamic_framerate = control_info
            case v4l2.ControlID.AUTO_WHITE_BALANCE:
                result.auto_white_balance = control_info
            case v4l2.ControlID.WHITE_BALANCE_TEMPERATURE:
                result.white_balance_temperature = control_info
            case v4l2.ControlID.BACKLIGHT_COMPENSATION:
                result.backlight_compensation = control_info
            case v4l2.ControlID.BRIGHTNESS:
                result.brightness = control_info
            case v4l2.ControlID.CONTRAST:
                result.contrast = control_info
            case v4l2.ControlID.GAIN:
                result.gain = control_info
            case v4l2.ControlID.GAMMA:
                result.gamma = control_info
            case v4l2.ControlID.HUE:
                result.hue = control_info
            case v4l2.ControlID.SATURATION:
                result.saturation = control_info
            case v4l2.ControlID.SHARPNESS:
                result.sharpness = control_info
            case _:
                result.other[control_info.id] = control.value

    return result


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


def _v4l2_values_from_control_values(values: ControlValues) -> dict[ControlID, int | None]:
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
            _log.debug("set control", device={self.device_name}, **{control_name: value})

        except OSError as err:
            match err.errno:
                case errno.EINVAL:
                    _log.warning(f"couldn't set {self.device_name} control, invalid argument", **{control_name: value})
                case errno.EACCES:
                    _log.warning(f"couldn't set {self.device_name} control, not writeable", **{control_name: value})
                case _:
                    raise
            return False

        return True


#
# Test program
#


def _main():
    from .devices import list_devices

    devices = list_devices()

    for device in devices:
        controls = read_device_controls(device.path).unwrap()
        print()
        _print_controls(
            controls,
            title=f"Controls for [bold cyan]{device.name}[/] [dim]({device.path})[/dim]",
        )


def _print_controls(controls: Controls, title: str = "Controls"):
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

    print(table)


if __name__ == "__main__":
    _main()
