# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Any, cast

from blinker import Signal
from pydantic import Field
from ulid import ULID

from ._base import CURRENT_FORMAT_VERSION, BaseModel, RegistryTrackedModel
from ._registry import Registry, ensure_ulid
from .board import Board, BoardDefn
from .parts import FiducialDefn, PartDefn
from .scripts import ScriptDefn


class Project(RegistryTrackedModel):
    name: str = "new project"

    part_defns: dict[ULID, PartDefn] = Field(default_factory=dict)
    fiducial_defns: dict[ULID, FiducialDefn] = Field(default_factory=dict)
    board_defns: dict[ULID, BoardDefn] = Field(default_factory=dict)
    script_defns: dict[ULID, ScriptDefn] = Field(default_factory=dict)
    boards: dict[ULID, Board] = Field(default_factory=dict)


class ProjectFile(BaseModel):
    version: str = CURRENT_FORMAT_VERSION
    project: Project


type ProjectItem = PartDefn | FiducialDefn | BoardDefn | ScriptDefn | Board


class ProjectActions:
    def __init__(self, project: Project) -> None:
        super().__init__()
        self.project = project

        self.item_updated = Signal()
        self.item_removed = Signal()

    def _collection_for(self, item: ProjectItem):
        match item:
            case PartDefn():
                collection = self.project.part_defns
            case FiducialDefn():
                collection = self.project.fiducial_defns
            case BoardDefn():
                collection = self.project.board_defns
            case ScriptDefn():
                collection = self.project.script_defns
            case Board():
                collection = self.project.boards
        return collection

    def update_item(self, item: ProjectItem):
        collection = self._collection_for(item)
        collection[item.ulid] = cast(Any, item)
        _ = self.item_updated.send(self, defn=item)

    def remove_item(self, item_ulid: str | ULID):
        ulid = ensure_ulid(item_ulid)

        for collection in (
            self.project.part_defns,
            self.project.fiducial_defns,
            self.project.board_defns,
            self.project.script_defns,
            self.project.boards,
        ):
            _ = collection.pop(ulid, None)

        Registry.current().remove(ulid)

        _ = self.item_removed.send(self, ulid=ulid)
