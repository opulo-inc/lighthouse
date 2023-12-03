# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Helper for webcam controls
"""

import json
from pathlib import Path

import v4l2py
import v4l2py.device

from common import log


class WebcamControls:
    _cam: v4l2py.Device | None = None

    def __init__(self):
        pass

    def open(self, device_id=1):
        self._cam = v4l2py.Device.from_id(device_id)
        self._cam.open()

    def close(self):
        if self._cam is None:
            return

        self._cam.close()
        self._cam = None

    def reset(self):
        # Reset all controls three times, as some menu controls will prevent
        # other controls from being written. Running through three times helps
        # ensure we get everything reset properly
        assert self._cam is not None
        assert self._cam.controls is not None

        log("resetting controls...")

        for _ in range(3):
            self.refresh()
            try:
                self._cam.controls.set_to_default()
            except PermissionError:
                self.refresh()
                pass

        log("controls reset")

    def refresh(self):
        # Small hack to work around v4l2py.Device not noticing when changing one
        # control effects another, such as changing to manual exposure allowing
        # exposure time to be written.
        assert self._cam is not None
        self._cam._init()

    @property
    def controls(self):
        assert self._cam is not None
        return self._cam.controls

    def apply(self, config: dict[str, int]):
        assert self._cam is not None
        assert self._cam.controls is not None

        for key, value in config.items():
            # Refresh the controls each iteration, as changing a control's value
            # can enable or disable another.
            self.refresh()

            control = self._cam.controls[key]

            if not control:
                log(f"unknown control {key}")
                continue

            value = int(value)

            if control.value == value:
                continue

            try:
                control.value = int(value)
                log(f"set {control.config_name} = {control.value}")

            except AttributeError as exc:
                log(f"couldn't set {control.config_name}: {exc}")
                pass

    def save(self, dest: Path = Path("./camera-settings.json")):
        assert self._cam is not None

        self.refresh()
        assert self._cam.controls is not None

        controls = {
            ctrl.config_name: ctrl.value for ctrl in self._cam.controls.values()
        }

        with dest.open("w") as fh:
            json.dump(controls, fh, indent=2)

        log(f"controls saved to {dest}")

    def load(self, src: Path = Path("./camera-settings.json")):
        log(f"loading controls from {src}...")

        if not src.exists():
            log("file not found, controls not loaded")
            return

        with src.open("r") as fh:
            config = json.load(fh)

        self.apply(config)

        log("controls loaded")
