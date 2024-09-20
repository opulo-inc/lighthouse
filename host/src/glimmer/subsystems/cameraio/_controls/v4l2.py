# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable

import linuxpy.video.device as v4l2

from glimmer.common import logging
from glimmer.common.result import Err, Ok, Result

from .types import ControlError, ControlInfo, ControlsInfoMap, ControlValues

_log = logging.bind(prefix="v4l2")


class V4L2Controls:
    def __init__(self, device: str):
        super().__init__()
        self.device = device

    def list_controls(self) -> Result[ControlsInfoMap, ControlError]:
        try:
            result = _list_controls(self.device)
            return Ok(result)
        except OSError as ioerr:
            return Err(ControlError.wrap(f"error reading device controls for {self.device}", ioerr))

    def read_controls(self) -> Result[ControlValues, ControlError]:
        try:
            result = _read_control_values(self.device)
            return Ok(result)
        except OSError as ioerr:
            return Err(ControlError.wrap(f"error reading device controls for {self.device}", ioerr))

    def set_controls(self, values: ControlValues) -> Result[ControlValues, ControlError]:
        try:
            _write_control_values(self.device, values)
            result = _read_control_values(self.device)
            return Ok(result)
        except OSError as ioerr:
            return Err(ControlError.wrap(f"error setting device controls for {self.device}", ioerr))


def _list_controls(device: str) -> ControlsInfoMap:
    camera = v4l2.Device(device)

    with camera:
        assert camera.controls is not None

        result = {}
        camera_controls: Iterable[v4l2.BaseControl] = camera.controls.values()

        for control in camera_controls:
            info = ControlInfo(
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
                    _log.warning("unknown control type", device=device, control=control)

            result[info.name] = info

    return result


def _read_control_values(device: str) -> ControlValues:
    controls = _list_controls(device)
    controls_values = {c.name: c.value for c in controls.values()}
    return ControlValues.from_v4l2(controls_values)


def _write_control_values(device: str, values: ControlValues):
    camera = v4l2.Device(device)

    with camera:
        writer = _ControlWriter(camera)

        controls_values = values.to_v4l2()

        for control, value in controls_values.items():
            writer.write(control, value)


class _ControlWriter:
    """Helper for writing controls

    This uses `set_controls_values` directly since linuxpy doesn't handle refreshing control flags automatically,
    which can lead to it thinking that a control isn't writeable even if it is. For example, enabling manual
    exposure allows the `exposure_time_absolute` control to be writeable, but linuxpy won't notice that.
    """

    def __init__(self, device):
        super().__init__()
        self.device = device

        self.raw_controls = {c.id: c for c in device.info.controls}
        self.parsed_controls = {c.config_name: c for c in device.controls.values()}

    def write(self, name: str, value) -> bool:
        if value is None:
            return False

        control = self.parsed_controls.get(name, None)
        if control is None:
            return False

        raw_control = self.raw_controls.get(control.id)
        if raw_control is None:
            return False

        v4l2.set_controls_values(self.device, [(raw_control, value)])

        return True
