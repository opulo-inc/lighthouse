# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import re

from . import gcode, i2c, xgzp6857d


class Machine:
    def __init__(self, session: gcode.GCodeSession):
        self.io = session
        self.i2c = i2c.I2C(self.io)

    def send(self, cmd: str) -> str:
        return self.io.request(cmd)

    def get_firmware_info(self):
        return self.send(gcode.encode(m=115))

    def tmc_info(self):
        return self.send(gcode.encode(m=122))

    def move(self, x=None, y=None, z=None, a=None, b=None):
        self.send(gcode.encode(g=0, x=x, y=y, z=z, a=a, b=b))

    def home(self, x=None, y=None, z=None):
        self.send(gcode.encode(g=28, x=x, y=y, z=z))

    def absolute_positioning(self):
        self.send(gcode.encode(g=90))

    def relative_positioning(self):
        self.send(gcode.encode(g=91))

    def get_machine_position(self):
        return self.send("M114")
        # resp = gcode.parse_multi_response(resp)
        # self.position = PositionReport.from_response(resp)
        # return self.position

    def enable_steppers(self):
        self.send(gcode.encode(m=17))

    def disable_steppers(self):
        self.send(gcode.encode(m=18))

    def set_leds(self, brightness: int = 255, red: int = 255, green: int = 255, blue: int = 255):
        self.send(gcode.encode(m=150, p=brightness, r=red, u=green, b=blue))

    def enable_leds(self):
        self.set_leds(255, 255, 255, 255)

    def disable_leds(self):
        self.set_leds(0, 0, 0, 0)

    def enable_vacuum(self, *, which: int):
        pump_idx = 0 if which == 0 else 2
        solenoid_idx = 1 if which == 0 else 3
        self.send(gcode.encode(m=106, p=pump_idx, s=255))
        self.send(gcode.encode(m=106, p=solenoid_idx, s=255))

    def disable_vacuum(self, *, which: int):
        pump_idx = 0 if which == 0 else 2
        solenoid_idx = 1 if which == 0 else 3
        self.send(gcode.encode(m=107, p=pump_idx, s=255))
        self.send(gcode.encode(m=107, p=solenoid_idx, s=255))

    def read_vacuum(self, *, which: int):
        # Set the i2c mux
        self.i2c.send(addr=0x70, data=bytes([1 if which == 0 else 2]))

        return xgzp6857d.read_pressure(
            i2c=self.i2c,
            pressure_range_factor=xgzp6857d.PressureRange.K_65_TO_130_KPA,
        )

    def rs485(self, packet: bytes) -> bytes | None:
        request = f"M485 {packet.hex()}"
        response = self.send(request)

        # Check for errors
        if response.startswith("rs485-reply: TIMEOUT"):
            return None
            # TODO: Raise a custom exception so this can be distinguished from
            # a serial timeout
            # msg = "Timed out while waiting for an RS485 response"
            # raise TimeoutError(msg)

        # Response looks like "rs485-reply: 0001000DE3000026800B5055530420383037"
        response_data = rs485_response_to_bytes(response)
        return response_data


RS485_RESPONSE_EXPR = re.compile(r"rs485-reply: (?P<data>[0-9A-Fa-f]+)")


def rs485_response_to_bytes(resp: str) -> bytes | None:
    matches = RS485_RESPONSE_EXPR.match(resp)

    if not matches:
        return None

    return bytes.fromhex(matches["data"])
