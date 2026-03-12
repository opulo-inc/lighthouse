# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Protocol

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec3
from glimmer.common.result import Ok
from glimmer.dogfood.app.feeders import InitializeResult
from glimmer.dogfood.app.job import Feeder


class IMachine(Protocol):
    def initialize_feeders(self, feeders: Iterable[Feeder]) -> Mapping[str, InitializeResult]: ...
    def get_default_pick_position(self) -> Vec3: ...
    def check_feeder_presence(self, feeder: Feeder) -> InitializeResult: ...
    def move_nozzle(self, nozzle: str, position: Vec3): ...
    def move_nozzle_to_safe_z(self, nozzle: str): ...


def create_machine_stub():
    stub = pstub.create(IMachine)
    pstub.method(stub.check_feeder_presence).return_value = Ok(None)
    pstub.method(stub.get_default_pick_position).return_value = Vec3()
    pstub.method(stub.move_nozzle).return_value = None
    pstub.method(stub.initialize_feeders).return_value = {}
    pstub.method(stub.move_nozzle_to_safe_z).return_value = None
    return stub
