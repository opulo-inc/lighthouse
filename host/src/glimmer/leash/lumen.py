# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import override

from glimmer import simulator
from glimmer.common import logging
from glimmer.machineio import LumenMotionController, MarlinI2CIO, MarlinRS485IO, SerialGCodeIO
from glimmer.machineio.lumen import find_lumen_serial_port
from glimmer.photonio import PhotonIO
from glimmer.pnp import ICameraIO, PickAndPlace

log = logging.bind(prefix="leash")


class Lumen:
    def __init__(self):
        super().__init__()
        self.gcodeio = SerialGCodeIO()
        self.i2cio = MarlinI2CIO(self.gcodeio)
        self.rs485io = MarlinRS485IO(self.gcodeio)
        self.photonio = PhotonIO(self.rs485io)
        self.motion = LumenMotionController(gcodeio=self.gcodeio, i2cio=self.i2cio)
        self.cameraio = _CameraIOStub()
        self.pnp = PickAndPlace(motion=self.motion, cameraio=self.cameraio)

    def connect(self, port: str | None = None):
        port = _find_port(port)
        self.gcodeio.connect_to_port(port)

    def disconnect(self):
        self.gcodeio.disconnect()

    def __enter__(self, *args, **kwargs):
        self.connect(*args, **kwargs)

    def __exit__(self, ttype, value, tb):
        self.disconnect()
        return ttype is None


def _find_port(port: str | None) -> str:
    if port is not None:
        return port

    port = find_lumen_serial_port()
    if port:
        log.success(f"found Lumen motherboard serial port at {port}")
        return port

    port = simulator.get_running_instance()
    if port:
        log.success(f"found simulator at {port}")
        return port

    msg = "No port specified and unable to find Lumen motherboard port automatically"
    raise RuntimeError(msg)


class _CameraIOStub(ICameraIO):
    @override
    def get_top_camera_snapshot(self) -> bytes:
        raise NotImplementedError
