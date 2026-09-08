# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.dogfood.common import rpc

from .service import Service


@rpc.controller(prefix="jobs")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    service: Final[Service]

    @rpc.method
    async def list(self) -> list[str]:
        return self.service.list()

    @rpc.method
    def create(self, name: str):
        self.service.create(name)

    @rpc.method
    def delete(self, name: str):
        self.service.delete(name)

    @rpc.method
    def rename(self, name: str, new_name: str):
        self.service.rename(name, new_name)

    @rpc.method
    def duplicate(self, name: str, new_name: str):
        self.service.duplicate(name, new_name)
