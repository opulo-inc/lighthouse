# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from . import v4l2
from .errors import (
    ControlReadError,
    ControlWriteError,
)
from .types import CameraConfig, CameraControls, CameraControlValues
from .v4l2.types import V4L2Error


class V4L2Controller:
    """Provides camera controls via libv4l2. (Linux only)"""

    def __init__(self, name: str, config: CameraConfig):
        super().__init__()
        self.name = name
        self.config = config

    def list_controls(self) -> CameraControls:
        if not self.config.device:
            raise ControlReadError()

        try:
            controls = v4l2.read_device_controls(self.config.device)
        except V4L2Error as err:
            raise ControlReadError() from err

        return controls

    def set_controls(self, values: CameraControlValues) -> CameraControls:
        if not self.config.device:
            raise ControlWriteError()

        # CURSED: HACK: Don't set contrast to < 2, it breaks the cameras. No, I'm not kidding.
        if values.contrast is not None and values.contrast < 2:
            values.contrast = 2

        try:
            controls = v4l2.write_device_controls(self.config.device, values)
        except V4L2Error as err:
            raise ControlWriteError() from err

        return controls
