# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.dogfood.app.preflight import check_feeder


class IMachineService(check_feeder.IMachineService, Protocol):
    def initialize_feeders(self) -> Sequence[str]: ...


@dataclass(kw_only=True)
class MachineServiceStub(check_feeder.MachineServiceStub, IMachineService):
    present_feeders_: list[str] = field(default_factory=list)

    @override
    def initialize_feeders(self):
        return self.present_feeders_

    @override
    def check_feeder_presence(self, feeder):
        return feeder in self.present_feeders_
