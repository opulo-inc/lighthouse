# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""
Camera controls via v4l2 / linuxpy.video

See:
- https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/control.html
- https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/ext-ctrls-camera.html

TODO: Eventually it probably makes sense to drop linuxpy since we're bypassing most of it anyway because its high-level
controls API isn't quite right for our use case.
"""

from __future__ import annotations

import errno
from typing import cast

from glimmer.cameraio2.model import controls
from glimmer.common import logging
from glimmer.common.result import Err, Ok, Result

from ._linuxpy import v4l2, v4l2_query_ext_ctrl
from .errors import (
    ControlError,
    ControlNotFoundError,
    ControlNotWritableError,
    ControlReadError,
    ControlValueError,
    ControlWriteError,
    DeviceError,
)

_log = logging.named("cameraio.v4l2")


def read_controls(device: str) -> Result[controls.ControlList, DeviceError | ControlReadError]:
    try:
        with v4l2.Device(device) as dev:
            return _read_controls(dev)

    except OSError as e:
        return Err(DeviceError(device, f"unable to read controls: {e.strerror or 'unknown os error'}"))


def _read_controls(dev: v4l2.Device) -> Result[controls.ControlList, DeviceError | ControlReadError]:
    if dev.controls is None:
        return Err(ControlReadError(dev.filename, "no controls found"))

    controls: controls.ControlList = [_convert_control(src_control) for src_control in dev.controls.values()]

    return Ok(controls)


def _convert_control(src: v4l2.BaseControl) -> controls.Control:
    flags = _convert_flags(src.flags)
    match src:
        case v4l2.MenuControl():
            return controls.MenuControl(
                id=src.id,
                name=src.config_name,
                description=src.name,
                flags=flags,
                value=cast(int, src.value),
                default=src.default,
                options=src.data,
            )
        case v4l2.BooleanControl():
            return controls.BoolControl(
                id=src.id,
                name=src.config_name,
                description=src.name,
                flags=flags,
                value=bool(src.value),
                default=src.default,
            )
        case v4l2.BaseNumericControl():
            return controls.IntControl(
                id=src.id,
                name=src.config_name,
                description=src.name,
                flags=flags,
                value=cast(int, src.value),
                default=src.default,
                min=src.minimum,
                max=src.maximum,
                step=src.step,
            )
        case _:
            return controls.UnknownControl(
                id=src.id,
                name=src.config_name,
                description=src.name,
                flags=flags,
                value=getattr(src, "value", None),
                default=getattr(src, "default", None),
            )


def _convert_flags(src: int) -> controls.Flags:
    return controls.Flags(
        is_disabled=bool(src & v4l2.ControlFlag.DISABLED),
        is_grabbed=bool(src & v4l2.ControlFlag.GRABBED),
        is_read_only=bool(src & v4l2.ControlFlag.READ_ONLY),
        is_update=bool(src & v4l2.ControlFlag.UPDATE),
        is_inactive=bool(src & v4l2.ControlFlag.INACTIVE),
        is_slider=bool(src & v4l2.ControlFlag.SLIDER),
        is_write_only=bool(src & v4l2.ControlFlag.WRITE_ONLY),
        is_volatile=bool(src & v4l2.ControlFlag.VOLATILE),
    )


def write_controls(
    device: str, values: controls.ControlValuesMap
) -> Result[controls.ControlList, ControlError | DeviceError]:
    ordered_values = _order_control_values(values)

    try:
        with v4l2.Device(device) as dev:
            if dev.info is None:
                return Err(DeviceError(device, "no controls found"))

            ctrls_by_id = {c.id: c for c in dev.info.controls}

            for ctrl_id, value in ordered_values:
                match _write_control(
                    device=dev,
                    ctrl_id=ctrl_id,
                    ctrl=ctrls_by_id.get(ctrl_id),
                    value=value,
                ):
                    case Err() as err:
                        return err
                    case _:
                        pass

            return _read_controls(dev)

    # This should generally only catch issues with opening the device, not with writing the controls.
    except OSError as e:
        return Err(DeviceError(device, f"unable to write controls: {e.strerror or 'unknown os error'}"))


_CONTROL_ORDER = (
    # During testing, the ELP cameras used on Lumen machines before V4 have a very odd behavior is power line frequency
    # is set after other items, so change it first!
    v4l2.ControlID.POWER_LINE_FREQUENCY,
    # Auto exposure mode needs to be set before setting exposure time and priority
    v4l2.ControlID.EXPOSURE_AUTO,
    v4l2.ControlID.EXPOSURE_ABSOLUTE,
    v4l2.ControlID.EXPOSURE_AUTO_PRIORITY,
    # Auto white balance needs to be set before trying to set the temp.
    v4l2.ControlID.AUTO_WHITE_BALANCE,
    v4l2.ControlID.WHITE_BALANCE_TEMPERATURE,
    # After this point, other controls in our testing seem to be order independent, however, these controls are present
    # on our cameras and are commonly used so we do them in a deterministic order here just to be consistent.
    v4l2.ControlID.BACKLIGHT_COMPENSATION,
    v4l2.ControlID.BRIGHTNESS,
    v4l2.ControlID.CONTRAST,
    v4l2.ControlID.SATURATION,
    v4l2.ControlID.HUE,
    v4l2.ControlID.GAMMA,
    v4l2.ControlID.GAIN,
    v4l2.ControlID.SHARPNESS,
)


def _order_control_values(values: controls.ControlValuesMap) -> list[tuple[int, controls.ControlValue]]:
    src = dict(values)
    dst = []

    for ctrl_id in _CONTROL_ORDER:
        if ctrl_id not in src:
            continue

        dst.append((ctrl_id, src.pop(ctrl_id)))

    for ctrl_id, value in src.items():
        dst.append((ctrl_id, value))

    return dst


def _get_control_name_from_id(control_id: int) -> str:
    try:
        return v4l2.ControlID(control_id).name.lower()
    except ValueError:
        return "unknown"


def _write_control(device: v4l2.Device, ctrl_id: int, ctrl: v4l2_query_ext_ctrl | None, value: controls.ControlValue):
    # NOTE: This uses the lower-level `set_controls_values()` directly since linuxpy doesn't handle refreshing control flags
    # automatically, which can lead to it thinking that a control isn't writeable even if it is. For example, enabling
    # manual exposure allows the `exposure_time_absolute` control to be writeable, but linuxpy won't notice that.
    name = _get_control_name_from_id(ctrl_id)
    control_details = f"{name} ({ctrl_id})"

    if ctrl is None:
        return Err(ControlNotFoundError(device.filename, control_details))

    try:
        v4l2.set_controls_values(device, [(ctrl, value)])
        _log.debug("wrote control", device=device.filename, control=control_details, value=value)

    except OSError as err:
        _log.debug(
            "error writing control", device=device.filename, control=control_details, value=value, error=str(err)
        )
        match err.errno:
            case errno.EINVAL:
                # Returned when the id, which, or value is invalid.
                return Err(
                    ControlValueError(
                        device.filename,
                        control_details,
                        value,
                    )
                )
            case errno.EINVAL:
                # Returned when value is out of bounds
                return Err(
                    ControlValueError(
                        device.filename,
                        control_details,
                        value,
                    )
                )
            case errno.EBUSY:
                # Returned when the device is temporarily unavailable.
                return Err(
                    ControlWriteError(
                        device.filename,
                        control_details,
                        err.strerror or "unknown os error",
                    )
                )
            case errno.EACCES:
                # Returned when the control isn't writeable, which can happen if it's marked as read-only or if it's
                # inactive.
                return Err(
                    ControlNotWritableError(
                        device.filename,
                        control_details,
                        err.strerror or "unknown os error",
                    )
                )
            case _:
                return Err(
                    ControlWriteError(
                        device.filename,
                        control_details,
                        err.strerror or "unknown os error",
                    )
                )

    return Ok(None)
