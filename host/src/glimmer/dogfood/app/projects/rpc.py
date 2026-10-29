# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from glimmer.common.result import unwrap
from glimmer.common.schema import Schema
from glimmer.dogfood.app.service_context import IServiceContext
from glimmer.dogfood.common import rpc

from .service import IReadOnlyService, Service


@rpc.controller(prefix="projects")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    ctx: Final[IServiceContext[Service]]
    ro_ctx: Final[IServiceContext[IReadOnlyService]]

    @rpc.notifier
    def changed(self, notify):
        with self.ro_ctx() as svc:
            on_list_changed = svc.on_list_changed
            notify(ProjectsList(items=svc.list()))

        def handle_changed(items: Sequence[str]):
            notify(ProjectsList(items=items))

        return on_list_changed(handle_changed)

    @rpc.method
    async def list(self) -> ProjectsList:
        with self.ro_ctx() as svc:
            return ProjectsList(items=svc.list())

    @rpc.method
    def create(self, name: str):
        with self.ctx() as svc:
            svc.create(name)

    @rpc.method
    def delete(self, name: str):
        with self.ctx() as svc:
            svc.delete(name)

    @rpc.method
    def rename(self, name: str, new_name: str):
        with self.ctx() as svc:
            svc.rename(name, new_name)

    @rpc.method
    def duplicate(self, name: str, new_name: str):
        with self.ctx() as svc:
            svc.duplicate(name, new_name)

    @rpc.method
    def import_toml(self, name: str, src: str):
        with self.ctx() as svc:
            svc.import_toml(name, src)

    @rpc.method
    def export_toml(self, name: str) -> str:
        with self.ctx() as svc:
            return svc.export_toml(name)

    @rpc.method
    def import_pos(self, name: str, src: str):
        with self.ctx() as svc:
            unwrap(svc.import_pos(name, src))


class ProjectsList(Schema, frozen=True):
    items: Sequence[str]
