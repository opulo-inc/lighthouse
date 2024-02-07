# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from . import gcode


class Machine:
    def __init__(self, sender):
        self.sender = sender

    def send(self, cmd: str) -> str:
        return self.sender.request(cmd)

    def move(self, x=None, y=None, z=None, a=None, b=None):
        self.send(gcode.encode(g=0, x=x, y=y, z=z, a=a, b=b))

    def home(self, x=None, y=None, z=None):
        self.send(gcode.encode(g=28, x=x, y=y, z=z))

    def absolute_positioning(self):
        self.send(gcode.encode(g=90))

    def relative_positioning(self):
        self.send(gcode.encode(g=91))

    def get_machine_position(self):
        pass
        # resp = self.send("M114")
        # resp = gcode.parse_multi_response(resp)
        # self.position = PositionReport.from_response(resp)
        # return self.position

    def enable_steppers(self):
        self.send(gcode.encode(m=17))

    def disable_steppers(self):
        self.send(gcode.encode(m=18))

    def get_firmware_info(self):
        return self.send(gcode.encode(m=115))

    def tmc_info(self):
        return self.send(gcode.encode(m=122))

    def rgb(self, r: int, g: int, b: int):
        self.send(gcode.encode(m=150, r=r, g=g, b=b))
