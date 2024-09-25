# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Helpers for working with v4l2 user/device controls.
"""

import linuxpy.video.device as v4l2
from rich import print

from glimmer.common.result import Err, Ok, Result

from . import _lowlevel
from .types import ControlInfo, Controls, ControlValues, V4L2Error


def read_device_controls(path: str) -> Result[Controls, V4L2Error]:
    result = []

    camera = v4l2.Device(path)

    try:
        with camera:
            assert camera.controls is not None
            result = _lowlevel.v4l2_controls_to_controls(camera.controls)
            return Ok(result)

    except OSError as err:
        return Err(V4L2Error.wrap(f"couldn't read controls for {path}", err))


def write_device_controls(path: str, values: ControlValues) -> Result[Controls, V4L2Error]:
    """Writes control values to the given device.

    Note: Due to how the underlying v4l2 API works, it's possible that specified values aren't completely applied or
    are applied differently. To help with this, we read back to the control values and return them, so users of this
    API can check the values and re-apply if needed.
    """
    v4l2_values = _lowlevel.v4l2_values_from_control_values(values)

    camera = v4l2.Device(path)

    try:
        with camera:
            writer = _lowlevel.ControlWriter(camera)

            for k, v in v4l2_values.items():
                writer.write(k, v)
    except OSError as err:
        return Err(V4L2Error.wrap(f"couldn't set controls for {path}", err))

    return read_device_controls(path)


def make_example_controls() -> Controls:
    return Controls(
        power_line_frequency=ControlInfo(
            id=_lowlevel.CommonControlIDs.power_line_frequency,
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
            id=_lowlevel.CommonControlIDs.auto_exposure_mode,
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
        exposure_time=ControlInfo(
            id=_lowlevel.CommonControlIDs.exposure_time,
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
            id=_lowlevel.CommonControlIDs.exposure_dynamic_framerate,
            name="exposure_dynamic_framerate",
            description="When auto exposre mode is set to 'auto' or 'aperture priority', this control determines if the device may dynamically vary the frame rate. By default this feature is disabled and the frame rate must remain constant.",
            type="bool",
            default=False,
            value=False,
            writeable=True,
        ),
        auto_white_balance=ControlInfo(
            id=_lowlevel.CommonControlIDs.auto_white_balance,
            name="white_balance_automatic",
            description="Automatic white balance",
            type="bool",
            default=False,
            value=False,
            writeable=True,
        ),
        white_balance_temperature=ControlInfo(
            id=_lowlevel.CommonControlIDs.white_balance_temperature,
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
            id=_lowlevel.CommonControlIDs.backlight_compensation,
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
            id=_lowlevel.CommonControlIDs.brightness,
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
            id=_lowlevel.CommonControlIDs.contrast,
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
            id=_lowlevel.CommonControlIDs.saturation,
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
            id=_lowlevel.CommonControlIDs.hue,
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
            id=_lowlevel.CommonControlIDs.gamma,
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
            id=_lowlevel.CommonControlIDs.gain,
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
            id=_lowlevel.CommonControlIDs.sharpness,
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
# Test program
#


def _main():
    from .devices import list_devices

    devices = list_devices()

    for device in devices:
        controls = read_device_controls(device.path).unwrap()
        print()
        print(
            _lowlevel.controls_to_rich_table(
                controls,
                title=f"Controls for [bold cyan]{device.name}[/] [dim]({device.path})[/dim]",
            )
        )


if __name__ == "__main__":
    _main()
