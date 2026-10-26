# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from glimmer.common.result import unwrap
from glimmer.common.schema import Schema
from glimmer.dogfood.common import rpc

from .service import Service


@rpc.controller(prefix="projects")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    rpcsvc: Final[rpc.IService]
    svc: Final[Service]

    def __post_init__(self):
        def notify_list_changed(projects_list: Sequence[str]):
            self.rpcsvc.notify("projects", ProjectsList(items=projects_list))

        self.svc.on_list_changed(notify_list_changed)
        notify_list_changed(self.svc.list())

    @rpc.method
    async def list(self) -> ProjectsList:
        return ProjectsList(items=self.svc.list())

    @rpc.method
    def create(self, name: str):
        self.svc.create(name)

    @rpc.method
    def delete(self, name: str):
        self.svc.delete(name)

    @rpc.method
    def rename(self, name: str, new_name: str):
        self.svc.rename(name, new_name)

    @rpc.method
    def duplicate(self, name: str, new_name: str):
        self.svc.duplicate(name, new_name)

    @rpc.method
    def import_toml(self, name: str, src: str):
        self.svc.import_toml(name, src)

    @rpc.method
    def export_toml(self, name: str) -> str:
        return self.svc.export_toml(name)

    @rpc.method
    def import_pos(self, name: str, src: str):
        unwrap(self.svc.import_pos(name, src))


class ProjectsList(Schema, frozen=True):
    items: Sequence[str]
