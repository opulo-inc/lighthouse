# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.cameraio.v4l2.controls import create_example_controls

from .types import CameraControlInfo, CameraControls, CameraControlValues


class StubController:
    """Provides a stub implementation of camera controls for testing.

    Initial controls are created from example data. Calling `set_controls()` will modify the reported state of controls
    read-back in `list_controls()`.
    """

    def __init__(self, name: str):
        super().__init__()
        self.name = name
        self._controls = create_example_controls()

    def list_controls(self) -> CameraControls:
        return self._controls

    def set_controls(self, values: CameraControlValues) -> CameraControls:
        for name, _ in CameraControls.model_fields.items():
            if name == "other":
                for k, info in self._controls.other.items():
                    info.value = values.other.get(k, info.value)
                continue

            info: CameraControlInfo = getattr(self._controls, name)
            info.value = getattr(values, name, info.value)

        return self.list_controls()
