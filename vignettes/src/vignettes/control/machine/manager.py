# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Machine control proof of concept

To run:

    cd ./vignettes
    hatch run machine-control
"""

from typing import cast

from vignettes.common.threads import WorkerThread
from vignettes.control import photon
from vignettes.control.concurrency import dispatcher, timeout

from . import gcode, machine, serialio


class MachineManager:
    """Manages the machine connection and communication.

    Run a separate thread that maintains the serial connection and runs requested
    commands.
    """

    def __init__(self):
        self._dispatcher = dispatcher.SequentialDispatcher()
        self._thread = WorkerThread(
            self._dispatcher.dispatch_one,
            name="machine-manager",
            debug=True,
        )

    @property
    def machine(self) -> machine.Machine:
        assert self._machine_proxy is not None
        return cast(machine.Machine, self._machine_proxy)

    @property
    def photon(self):
        assert self._photon_proxy is not None
        return cast(photon.Photon, self._photon_proxy)

    def start(self):
        self._thread.start()

    def stop(self):
        self._thread.stop()

    def connect(
        self,
        *,
        serial_port_name: str,
        serial_timeout: float = 1,
        machine_timeout: timeout.TimeoutLike = 10,
    ):
        self._serial_port_name = serial_port_name
        self._serial_timeout = serial_timeout
        self._machine_timeout = machine_timeout
        return self._dispatcher.defer(self._connect)

    def _connect(self):
        self._port = serialio.open(
            self._serial_port_name, read_timeout=self._serial_timeout, write_timeout=self._serial_timeout
        )
        self._session = gcode.GCodeSession(self._port, timeout=self._machine_timeout)
        self._machine = machine.Machine(self._session)
        self._machine_proxy = dispatcher.DeferredObjectProxy(self._machine, self._dispatcher)
        self._photon = photon.Photon(self._machine.rs485)
        self._photon_proxy = dispatcher.DeferredObjectProxy(self._photon, self._dispatcher)
