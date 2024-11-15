# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""Interfaces for machine-related I/O."""

from .gcodeio import CommandError, FatalError, GCodeIOError, GCodeIOState, GCodeIOStub, IGCodeIO, NotConnectedError
from .i2cio import II2CIO, I2CError, I2CIOStub
from .rs485io import (
    IRS485IO,
    RS485Error,
    RS485IOStub,
    RS485ReadError,
    RS485TimeoutError,
    RS485UnexpectedPacketError,
    RS485WriteError,
)
from .serialio import ISerialTextIO

__all__ = [
    "CommandError",
    "FatalError",
    "GCodeIOError",
    "GCodeIOState",
    "GCodeIOStub",
    "I2CError",
    "I2CIOStub",
    "IGCodeIO",
    "II2CIO",
    "IRS485IO",
    "ISerialTextIO",
    "NotConnectedError",
    "RS485Error",
    "RS485IOStub",
    "RS485ReadError",
    "RS485TimeoutError",
    "RS485UnexpectedPacketError",
    "RS485WriteError",
]
