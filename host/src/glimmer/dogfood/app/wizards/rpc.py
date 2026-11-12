# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from glimmer.common.schema import Schema
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.wizard.rpc import Wizard

from . import service as s


@rpc.controller(prefix="wizards")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    rpcsvc: rpc.IService
    svc: s.Service

    def __post_init__(self):
        def notify_changed(svc: s.Service):
            self.rpcsvc.notify("wizards", Wizards.from_service(svc))

        self.svc.on_changed(notify_changed)

    @rpc.method
    async def get(self) -> Wizards:
        return Wizards.from_service(self.svc)

    @rpc.method
    def cancel(self) -> None:
        self.svc.cancel()


class Wizards(Schema, frozen=True):
    current: Wizard | None
    previous: Wizard | None

    @classmethod
    def from_service(cls, svc: s.Service) -> Wizards:
        return cls(
            current=Wizard.from_model(svc.current.get()) if svc.current else None,
            previous=Wizard.from_model(svc.previous.get()) if svc.previous else None,
        )
