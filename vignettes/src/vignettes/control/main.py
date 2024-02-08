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

from vignettes.common import log
from vignettes.common.threads import WorkerThread

from . import dispatcher, gcode, machine, serialio


def do_the_thing(m: machine.Machine, thing: str):
    if thing == "info":
        return m.get_firmware_info()

    return m.get_machine_position()


def main(*args):
    dispatcher_ = dispatcher.CallQueueDispatcher()
    dispatcher_thread = WorkerThread(dispatcher_.dispatch, debug=True)
    dispatcher_thread.start()

    port = serialio.open(args[0])
    session = gcode.GCodeSession(port)
    machine_ = machine.Machine(session)
    machine_proxy = dispatcher.CallQueueObjectProxy(machine_, dispatcher_)

    p1 = machine_proxy.get_firmware_info()
    log(p1)

    p2 = machine_proxy.get_machine_position.promise().result()
    log(p2)

    dispatcher_thread.stop()


if __name__ == "__main__":
    main(*sys.argv[1:])
