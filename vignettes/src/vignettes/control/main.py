# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Machine control proof of concept

To run:

    cd ./vignettes
    hatch run machine-control
"""

import readline
import sys

from vignettes.common import log

from . import serialio
from . import machine
from . import gcode


def main(*args):
    port = serialio.open(args[0])
    s = gcode.Sender(port)
    m = machine.Machine(s)

    log(m.get_firmware_info())

    # while True:
    #     command = input("> ")
    #     port.writeline(command)
    #     print(port.readline())


if __name__ == "__main__":
    main(*sys.argv[1:])
