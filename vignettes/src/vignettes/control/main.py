# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Machine control proof of concept

To run:

    cd ./vignettes
    hatch run machine-control
"""

import colorsys
import sys
import time

from vignettes.common import log
from vignettes.common.threads import WorkerThread

from . import photon
from .concurrency import dispatcher, timeout
from .machine import gcode, machine, serialio


class MachineManager:
    """Manages the machine connection and communication.

    Run a separate thread that maintains the serial connection and runs requested
    commands.
    """

    def __init__(self, *, serial_port_name: str, serial_timeout: float = 1, machine_timeout: timeout.TimeoutLike = 10):
        self._serial_port_name = serial_port_name
        self._serial_timeout = serial_timeout
        self._machine_timeout = machine_timeout
        self._dispatcher = dispatcher.CallQueueDispatcher()
        self._thread = WorkerThread(self._dispatcher.dispatch, debug=True)

    @property
    def machine(self):
        assert self._machine_proxy is not None
        return self._machine_proxy

    @property
    def photon(self):
        assert self._photon_proxy is not None
        return self._photon_proxy

    def start(self):
        self._thread.start()

    def stop(self):
        self._thread.stop()

    def connect(self):
        return self._dispatcher.queue(self._connect)

    def _connect(self):
        self._port = serialio.open(
            self._serial_port_name, read_timeout=self._serial_timeout, write_timeout=self._serial_timeout
        )
        self._session = gcode.GCodeSession(self._port, timeout=self._machine_timeout)
        self._machine = machine.Machine(self._session)
        self._machine_proxy = dispatcher.CallQueueObjectProxy(self._machine, self._dispatcher)
        self._photon = photon.Photon(self._machine.rs485)
        self._photon_proxy = dispatcher.CallQueueObjectProxy(self._photon, self._dispatcher)


def main(*args):
    mm = MachineManager(serial_port_name=args[0])
    mm.start()
    mm.connect().result()

    try:
        log("Connected, getting firmware info...")
        p1 = mm.machine.get_firmware_info()
        log(p1.splitlines()[0])

        log("Getting machine position...")
        p2 = mm.machine.get_machine_position()
        log(p2)

        log("Reading vacuum...")
        p3 = mm.machine.read_vacuum.promise(which=1)

        while not p3.settled:
            time.sleep(0.1)
            log("waiting...")

        log(p3.result())

        log("Scanning feeders")
        found = mm.photon.scan(start=1, end=6)

        log(f"Found {len(found)} feeders")

        for addr, uuid in found.items():
            protocol_version = mm.photon.get_protocol_version(addr)
            log(f"Found {uuid} @ {addr}, protocol version: {protocol_version}")

            if mm.photon.initialize(addr, uuid):
                log(f"Initialized {uuid}")
            else:
                log(f"Failed to initialize {uuid}!")
                continue

            mm.photon.identify(uuid)
            log(f"Asked feeder {uuid} to identify itself")

            expected_time = mm.photon.feed(addr, 10)
            log(f"Sent feed command, expected time {expected_time}")

            # Right now it takes about 2 seconds for the feeder to start talking
            # again, not sure why.
            time.sleep(1.8)
            status = mm.photon.feed_status(addr)
            log(f"Move status: {status}")

        for n in range(100):
            r, g, b = colorsys.hsv_to_rgb(n / 100, 1, 1)
            mm.machine.set_leds(255, int(r * 255), int(g * 255), int(b * 255))

        log("Done!")
    except TimeoutError:
        log("Operation timed out, exiting")

    mm.stop()


if __name__ == "__main__":
    main(*sys.argv[1:])
