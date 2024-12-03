# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import override

from glimmer.common import logging
from glimmer.machineio.lumen_machineio import LumenMachineIO
from glimmer.pnp import ICameraIO, PickAndPlace

log = logging.bind(prefix="leash")


class Lumen:
    def __init__(self):
        super().__init__()
        self.machineio = LumenMachineIO()
        self.cameraio = _CameraIOStub()
        self.pnp = PickAndPlace(motion=self.machineio.motion(), cameraio=self.cameraio)

    def connect(self, port: str | None = None):
        self.machineio.startup()

    def disconnect(self):
        self.machineio.shutdown()

    def __enter__(self, *args, **kwargs):
        self.connect(*args, **kwargs)

    def __exit__(self, ttype, value, tb):
        self.disconnect()
        return ttype is None


class _CameraIOStub(ICameraIO):
    @override
    def get_top_camera_snapshot(self) -> bytes:
        raise NotImplementedError
