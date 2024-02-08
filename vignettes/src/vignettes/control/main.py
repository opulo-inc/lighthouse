# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Machine control proof of concept

To run:

    cd ./vignettes
    hatch run machine-control
"""

import sys
import time

from vignettes.common import log
from vignettes.common.threads import WorkerThread

from . import dispatcher, gcode, machine, serialio


class MachineManager:
    """Manages the machine connection and communication.

    Run a separate thread that maintains the serial connection and runs requested
    commands.
    """

    def __init__(self, *, serial_port_name: str):
        self._serial_port_name = serial_port_name
        self._dispatcher = dispatcher.CallQueueDispatcher()
        self._thread = WorkerThread(self._dispatcher.dispatch, debug=True)

    @property
    def machine(self):
        assert self._machine_proxy is not None
        return self._machine_proxy

    def start(self):
        self._thread.start()

    def stop(self):
        self._thread.stop()

    def connect(self):
        return self._dispatcher.queue(self._connect)

    def _connect(self):
        self._port = serialio.open(self._serial_port_name)
        self._session = gcode.GCodeSession(self._port)
        self._machine = machine.Machine(self._session)
        self._machine_proxy = dispatcher.CallQueueObjectProxy(self._machine, self._dispatcher)


def main(*args):
    mm = MachineManager(serial_port_name=args[0])
    mm.start()
    mm.connect().result()

    p1 = mm.machine.get_firmware_info()
    log(p1)

    p2 = mm.machine.get_machine_position()
    log(p2)

    p3 = mm.machine.read_vacuum.promise()

    log("Waiting on vacuum reading...")
    while not p3.settled:
        time.sleep(0.25)
        log(".")

    log(p3.result())

    mm.stop()


if __name__ == "__main__":
    main(*sys.argv[1:])
