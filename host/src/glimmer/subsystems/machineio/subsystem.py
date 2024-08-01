# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import Any, Protocol

import pydantic
from serial import SerialException

from glimmer.common import logging
from glimmer.common.fura import IServiceContext
from glimmer.common.threading.promise import Promise
from glimmer.subsystems.settings import use_settings_section
from glimmer.subsystems.settings.subsystem import UseSectionSetter

from . import _pyserial_serialio
from ._marlin_i2cio import MarlinI2CIO
from ._marlin_rs485io import MarlinRS485IO
from ._serial_gcodeio import SerialGCodeIO
from .gcodeio import AbstractGCodeIO
from .i2cio import AbstractI2CIO
from .rs485io import AbstractRS485IO
from .serialio import AbstractSerialTextIO

log = logging.bind(prefix="machineio")


class _MachineIOState(pydantic.BaseModel):
    connected: bool = False
    port: str | None = None
    error: str | None = None


class _MachineIOSubsystem:
    _serialio: AbstractSerialTextIO | None = None
    _gcodeio: SerialGCodeIO | None = None
    _rs485io: MarlinRS485IO | None = None
    _i2cio: MarlinI2CIO | None = None
    state: _MachineIOState

    def __init__(self, context: IServiceContext, save_settings: UseSectionSetter):
        super().__init__()
        self.context = context
        self.save_settings = save_settings
        self.state = _MachineIOState()

    def update_state(self):
        is_connected = self.is_connected()
        did_connect = self.state.connected is False and is_connected is True
        did_disconnect = self.state.connected is True and is_connected is False

        self.state.connected = is_connected

        self.context.fire_event("machineio.on_state_changed", self.state)

        if did_connect:
            self.context.fire_event("machineio.on_connected", port=self.state.port)
        if did_disconnect:
            log.info("disconnected")
            self.context.fire_event("machineio.on_disconnected")

    def is_connected(self):
        return self._gcodeio is not None and not self._gcodeio.stopped

    def gcodeio(self) -> AbstractGCodeIO | None:
        return self._gcodeio

    def rs485io(self) -> AbstractRS485IO | None:
        return self._rs485io

    def i2cio(self) -> AbstractI2CIO | None:
        return self._i2cio

    def handle_settings_changed(self, section: dict[str, Any]):
        # Note: basically only reacts to the initial settings change, as subsequent calls to connect() will update the
        # settings with the port specified.
        port = section.get("port", self.state.port)

        if port == self.state.port:
            return

        log.debug("connecting from port setting", port=port)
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
        port: str | None,
    ):
        if port is None:
            if self.is_connected():
                self.disconnect()
            self.update_state()
            return False

        if self.is_connected():
            assert self._serialio is not None

            if self._serialio.name == port:
                logging.info(f"already connected to {port}, doing nothing")
                self.update_state()
                return True

            self.disconnect()

        log.info(f"connecting to {port}...")
        self.state.port = port
        self.state.error = None

        try:
            self._serialio = _pyserial_serialio.open(port)
            self._gcodeio = SerialGCodeIO(self._serialio)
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

        # Save port to settings
        _ = self.save_settings(dict(port=port))

        return True

    def disconnect(self):
        did_disconnect = False

        if self._gcodeio:
            self._gcodeio.stop()
            self._gcodeio = None
            self._i2cio = None
            self._rs485io = None
            did_disconnect = True

        if self._serialio:
            self._serialio.close()
            self._serialio = None
            did_disconnect = True

        if did_disconnect:
            log.success("disconnected")
            self.update_state()

    def send(self, command: str) -> str:
        gcodeio = self.gcodeio()
        if gcodeio is None:
            msg = "Not connected"
            raise RuntimeError(msg)
        return gcodeio.send(command).result()


class MachineIO(Protocol):
    def is_connected(self) -> bool: ...
    def gcodeio(self) -> AbstractGCodeIO | None: ...
    def i2cio(self) -> AbstractI2CIO | None: ...
    def rs485io(self) -> AbstractRS485IO | None: ...


def setup_subsystem(context: IServiceContext) -> MachineIO:
    listen_settings, save_settings = use_settings_section(context, "machineio")

    subsystem = _MachineIOSubsystem(context, save_settings)

    context.listen("on_stop", lambda: subsystem.disconnect())
    listen_settings(subsystem.handle_settings_changed)

    context.register_command("machineio.get_state", lambda: subsystem.state)
    context.register_command("machineio.connect", subsystem.connect)
    context.register_command("machineio.send", subsystem.send)

    return subsystem
