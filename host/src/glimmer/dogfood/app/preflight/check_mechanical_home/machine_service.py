# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.dogfood.framework import Ok, Result


class IMachineService(Protocol):
    def is_mechanically_homed(self) -> bool: ...
    def prepare_for_mechanical_home(self) -> None: ...
    def mechanical_home(self) -> Result[None]: ...


@dataclass(kw_only=True)
class MachineServiceStub(IMachineService):
    is_mechanically_homed_: bool = False
    prepare_for_mechanical_home_called_: bool = False
    mechanical_home_result_: Result[None] = field(default_factory=lambda: Ok(None))

    @override
    def is_mechanically_homed(self) -> bool:
        return self.is_mechanically_homed_

    @override
    def prepare_for_mechanical_home(self) -> None:
        self.prepare_for_mechanical_home_called_ = True

    @override
    def mechanical_home(self) -> Result[None]:
        return self.mechanical_home_result_
