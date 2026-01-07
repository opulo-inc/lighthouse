# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

from glimmer.common import protocol_stub as pstub
from glimmer.common.result import Ok, Result


class IMachineService(Protocol):
    def is_mechanically_homed(self) -> bool: ...
    def prepare_for_mechanical_home(self) -> None: ...
    def mechanical_home(self) -> Result[None]: ...


def create_machine_service_stub() -> IMachineService:
    stub = pstub.create(IMachineService)
    pstub.method(stub.is_mechanically_homed).return_value = False
    pstub.method(stub.prepare_for_mechanical_home).return_value = None
    pstub.method(stub.mechanical_home).return_value = Ok(None)
    return stub
