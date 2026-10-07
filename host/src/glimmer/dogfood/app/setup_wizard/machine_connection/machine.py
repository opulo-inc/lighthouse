# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

from glimmer.common import protocol_stub as pstub
from glimmer.common.result import Err, Ok
from glimmer.machineio.gcodeio import GCodeIOError

from .model import ConnectionStatus


class IMachine(Protocol):
    def connection_status(self) -> ConnectionStatus: ...
    def connect(self, port: str | None) -> ConnectionStatus: ...


def create_machine_stub(*, connected: bool = True) -> IMachine:
    stub = pstub.create(IMachine)
    if connected:
        pstub.method(stub.connect).return_value = Ok("stub connection")
        pstub.method(stub.connection_status).return_value = Ok("stub connection")
    else:
        pstub.method(stub.connect).return_value = Err(GCodeIOError("stub connection failed"))
        pstub.method(stub.connection_status).return_value = Err(GCodeIOError("stub connection failed"))
    return stub
