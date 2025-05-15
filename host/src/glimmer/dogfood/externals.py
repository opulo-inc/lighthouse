# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


# TODO: These are external interfaces that should, probably, at some point, be refactored and moved elsewhere.

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol

import glimmer.app.settings
import glimmer.cameraio
import glimmer.machineio
import glimmer.pnp


# TODO: This should maybe live elsewhere.
class ILumen(Protocol):
    # TODO: Naming is hard. I don't love just naming this "Lumen", but it works okay for now. This is essentially a
    # service locator or container. Having this interface makes it easier to test the app by using the simulator or
    # stub implementations.
    machineio: glimmer.machineio.IMachineIO
    cameraio: glimmer.cameraio.ICameraIO
    pnp: glimmer.pnp.PickAndPlace

    def connect(self): ...
    def disconnect(self): ...


type ILumenFactory = Callable[[glimmer.app.settings.GlimmerSettings], ILumen]
