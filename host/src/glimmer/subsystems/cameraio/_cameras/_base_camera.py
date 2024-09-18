# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from blinker import Signal

from .types import CameraState, ICamera


class BaseCamera(ICamera):
    def __init__(self):
        super().__init__()
        self.state = CameraState()
        self.on_state_changed = Signal()

    def reset_state(self):
        self.state.reset()
        _ = self.on_state_changed.send()

    def update_state(self, **kwargs):
        self.state = self.state.model_copy(update=kwargs)
        _ = self.on_state_changed.send()
