# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol, override

from glimmer.common.result import Ok, Result


class IPneumatics(Protocol):
    def enable_vacuum(self, nozzle: int) -> Result[None, PneumaticsError]: ...
    def disable_vacuum(self, nozzle: int) -> Result[None, PneumaticsError]: ...


class PneumaticsStub(IPneumatics):
    def __init__(self) -> None:
        super().__init__()

    @override
    def enable_vacuum(self, nozzle: int) -> Result[None, PneumaticsError]:
        return Ok()

    @override
    def disable_vacuum(self, nozzle: int) -> Result[None, PneumaticsError]:
        return Ok()


class PneumaticsError(Exception):
    pass
