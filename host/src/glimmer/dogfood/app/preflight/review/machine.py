# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec2, Vec3


class IMachine(Protocol):
    def move_to_park(self) -> None: ...
    def move_head(self, position: Vec2) -> None: ...
    def move_nozzle(self, nozzle: str, position: Vec3) -> None: ...


def create_machine_stub() -> IMachine:
    stub = pstub.create(IMachine)
    pstub.method(stub.move_to_park).return_value = None
    pstub.method(stub.move_head).return_value = None
    pstub.method(stub.move_nozzle).return_value = None
    return stub
