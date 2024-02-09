# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import enum
import re
import time

from . import gcode


class Machine:
    def __init__(self, sender):
        self.sender = sender

    def send(self, cmd: str) -> str:
        return self.sender.request(cmd)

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
        self.i2c_send(0x70, bytes([1 if which == 0 else 2]))

        # Configure measurement
        self.i2c_send(0x6D, bytes([0x30, 0x0A]))

        # Wait for measurement
        time.sleep(0.2)

        # Readback bytes
        result_bytes = []

        for n in range(3):
            self.i2c_send(0x6D, bytes([0x06 + n]))
            byte = i2c_response_to_byte(self.i2c_request(0x6D, 1, I2COutputStyle.HEX_BYTES))
            if byte is None:
                msg = "Could not read byte from i2c response"
                raise RuntimeError(msg)
            result_bytes.append(byte)

        return result_bytes[0] << 16 | result_bytes[1] << 8 | result_bytes[2]

    def i2c_send(self, addr: int, data: bytes):
        self.i2c_send_ll(addr=addr)
        for byte in data:
            self.i2c_send_ll(byte=byte)
        self.i2c_send_ll(send=True)

    def i2c_send_ll(
        self, addr: int | None = None, byte: int | None = None, rewind: bool | None = None, send: bool | None = None
    ):
        return self.send(gcode.encode(m=260, a=addr, b=byte, r=rewind, s=send))

    def i2c_request(self, addr: int, count: int, style: "I2COutputStyle | None" = None):
        # Response looks like "echo:i2c-reply: from:109 bytes:1 data:00"
        return self.send(gcode.encode(m=261, a=addr, b=count, s=int(style) if style else None))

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


I2C_RESPONSE_EXPR = re.compile(r"echo:i2c-reply: from:(?P<addr>\d+) bytes:(?P<bytes>\d+) data:(?P<data>[0-9A-Fa-f]+)")


def i2c_response_to_byte(resp: str) -> int | None:
    # TODO: Handle multibyte responses
    matches = I2C_RESPONSE_EXPR.match(resp)

    if not matches:
        return None

    return int(matches["data"], base=16)


class I2COutputStyle(enum.IntEnum):
    RAW = 0
    HEX_BYTES = 1
    DECIMAL_VALUE = 2
    DECIMAL_BYTES = 3


RS485_RESPONSE_EXPR = re.compile(r"rs485-reply: (?P<data>[0-9A-Fa-f]+)")


def rs485_response_to_bytes(resp: str) -> bytes | None:
    matches = RS485_RESPONSE_EXPR.match(resp)

    if not matches:
        return None

    return bytes.fromhex(matches["data"])
