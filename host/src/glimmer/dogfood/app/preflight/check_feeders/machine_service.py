# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec3
from glimmer.dogfood.app.preflight import check_feeder


class IMachineService(check_feeder.IMachineService, Protocol):
    def initialize_feeders(self) -> Sequence[str]: ...


def create_machine_service_stub():
    stub = pstub.create(IMachineService)
    pstub.method(stub.check_feeder_presence).return_value = False
    pstub.method(stub.fallback_feeder_pick_position).return_value = Vec3()
    pstub.method(stub.move_nozzle).return_value = None
    pstub.method(stub.initialize_feeders).return_value = []
    return stub
