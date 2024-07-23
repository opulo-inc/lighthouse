# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import Any

import pydantic
from serial import SerialException

from glimmer.common import logging
from glimmer.common.fura import IServiceContext
from glimmer.common.threading.promise import Promise
from glimmer.subsystems.rpc.subsystem import RPCServerSubsystem
from glimmer.subsystems.settings import use_settings_section

from . import _pyserial_serialio
from ._marlin_i2cio import MarlinI2CIO
from ._marlin_rs485io import MarlinRS485IO
from ._serial_gcodeio import SerialGCodeIO
from .gcodeio import AbstractGCodeIO
from .i2cio import AbstractI2CIO
from .rs485io import AbstractRS485IO
from .serialio import AbstractSerialTextIO

log = logging.bind(prefix="gcodeio")


class GCodeIOState(pydantic.BaseModel):
    connected: bool = False
    port: str | None = None
    error: str | None = None


class GCodeIOSubsystem:
    _serial: AbstractSerialTextIO | None = None
    _gcodeio: SerialGCodeIO | None = None
    _rs485io: MarlinRS485IO | None = None
    _i2cio: MarlinI2CIO | None = None
    state: GCodeIOState

    def __init__(self, context: IServiceContext):
        super().__init__()
        self.context = context
        self.state = GCodeIOState()

    def update_state(self):
        did_connect = self.state.connected is False and self.connected is True
        did_disconnect = self.state.connected is True and self.connected is False

        self.state.connected = self.connected

        self.context.fire_event("gcodeio.on_state_changed", self.state)

        if did_connect:
            self.context.fire_event("gcodeio.on_connected", port=self.state.port)
        if did_disconnect:
            log.info("disconnected")
            self.context.fire_event("gcodeio.on_disconnected")

    @property
    def connected(self):
        return self._gcodeio is not None and not self._gcodeio.stopped

    @property
    def gcodeio(self) -> AbstractGCodeIO | None:
        return self._gcodeio

    @property
    def rs485io(self) -> AbstractRS485IO | None:
        return self._rs485io

    @property
    def i2cio(self) -> AbstractI2CIO | None:
        return self._i2cio

    def handle_settings_changed(self, section: dict[str, Any]):
        port = section.get("port", self.state.port)

        if self.connected and port == self.state.port:
            return

        log.debug("Port setting changed", old=self.state.port, new=port)
        _ = self.connect(port=port)

    def _handle_gcodeio_result(self, promise: Promise):
        # If this was invoked from a stale gcodeio instance, ignore it.
        if self._gcodeio is None or promise is not self._gcodeio.promise:
            return

        if promise.rejected:
            self.state.error = str(promise.error)
        self.update_state()

    def connect(
        self,
        *,
        port: str,
    ):
        if self.connected:
            assert self._gcodeio is not None

            if self._gcodeio.io.name == port:
                logging.info(f"already connected to {port}, doing nothing")
                return True

            self.disconnect()

        log.info(f"connecting to {port}...")
        self.state.port = port
        self.state.error = None

        try:
            self._serial = _pyserial_serialio.open(port)
            self._gcodeio = SerialGCodeIO(self._serial)
            self._gcodeio.promise.add_settled_callback(self._handle_gcodeio_result)
            self._gcodeio.start()

        except (SerialException, OSError, RuntimeError) as error:
            log.error(f"could not connect to {port}", error=error)
            self.state.error = str(error)
            self.update_state()
            return False

        self._i2cio = MarlinI2CIO(self._gcodeio)
        self._rs485io = MarlinRS485IO(self._gcodeio)

        log.success(f"connected to {port}")
        self.update_state()

        return True

    def disconnect(self):
        did_disconnect = False

        if self._gcodeio:
            self._gcodeio.stop()
            self._gcodeio = None
            self._i2cio = None
            self._rs485io = None
            did_disconnect = True

        if self._serial:
            self._serial.close()
            self._serial = None
            did_disconnect = True

        if did_disconnect:
            log.success("disconnected")
            self.update_state()

    def send(self, command: str) -> str:
        if self.gcodeio is None:
            msg = "Not connected"
            raise RuntimeError(msg)
        return self.gcodeio.send(command).result()


def setup_subsystem(context: IServiceContext):
    from glimmer.app.registry import REGISTRY

    from .rpc import GCodeIORPC

    subsystem = GCodeIOSubsystem(context)

    context.listen("on_stop", lambda: subsystem.disconnect())
    context.listen(*use_settings_section("gcodeio", subsystem.handle_settings_changed))

    context.register_command("gcodeio.get_state", lambda: subsystem.state)
    context.register_command("gcodeio.connect", subsystem.connect)
    context.register_command("gcodeio.send", subsystem.send)

    # TODO: This should change once I figure out how RPCs should work.
    REGISTRY.get(RPCServerSubsystem).register(GCodeIORPC(context))

    return subsystem
