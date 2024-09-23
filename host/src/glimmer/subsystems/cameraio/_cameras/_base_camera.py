# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import override

from glimmer.common.events import Emitter, Event
from glimmer.common.result import Err, Result

from .types import CameraError, CameraState, Controls, ControlsNotSupportedError, ControlValues, ICamera


class BaseCamera(ICamera):
    def __init__(self):
        super().__init__()
        self.state = CameraState()
        self._on_state_changed = Emitter[CameraState]()
        self.on_state_changed: Event[CameraState] = self._on_state_changed.event

    def reset_state(self):
        self.state.reset()
        self._on_state_changed.fire(self.state)

    def update_state(self, **kwargs):
        self.state = self.state.model_copy(update=kwargs)
        self._on_state_changed.fire(self.state)

    @override
    async def read_controls(self) -> Result[Controls, CameraError]:
        return Err(ControlsNotSupportedError())

    @override
    async def write_controls(self, values: ControlValues) -> Result[Controls, CameraError]:
        return Err(ControlsNotSupportedError())
