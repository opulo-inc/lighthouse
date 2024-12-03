# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import atexit

from glimmer.cameraio import CameraIO
from glimmer.common import logging
from glimmer.machineio import LumenMachineIO
from glimmer.pnp import PickAndPlace

log = logging.bind(prefix="leash")


class Lumen:
    def __init__(self):
        super().__init__()
        self.machineio = LumenMachineIO()
        self.cameraio = CameraIO()
        self.pnp = PickAndPlace(motion=self.machineio.motion(), cameraio=self.cameraio)

    def connect(self, port: str | None = None):
        self.machineio.startup(port)
        self.cameraio.startup()

        atexit.register(self.disconnect)

    def disconnect(self):
        atexit.unregister(self.disconnect)

        self.machineio.shutdown()
        self.cameraio.shutdown()

    def __enter__(self, *args, **kwargs):
        self.connect(*args, **kwargs)

    def __exit__(self, ttype, value, tb):
        self.disconnect()
        return ttype is None
