# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Annotated, Any, Literal, cast

from pydantic import Discriminator, Field
from ulid import ULID

from glimmer.common.events import Emitter, Event

from .base import CURRENT_FORMAT_VERSION, RegistryTrackedModel
from .board import Board, BoardDefn
from .parts import FiducialDefn, PartDefn
from .registry import Registry, ensure_ulid
from .scripts import ScriptDefn


class Project(RegistryTrackedModel):
    kind: Literal["Project"] = "Project"

    version: str = CURRENT_FORMAT_VERSION
    name: str = "new project"

    part_defns: dict[ULID, PartDefn] = Field(default_factory=dict)
    fiducial_defns: dict[ULID, FiducialDefn] = Field(default_factory=dict)
    board_defns: dict[ULID, BoardDefn] = Field(default_factory=dict)
    script_defns: dict[ULID, ScriptDefn] = Field(default_factory=dict)
    boards: dict[ULID, Board] = Field(default_factory=dict)


type ProjectItem = PartDefn | FiducialDefn | BoardDefn | ScriptDefn | Board
type DiscriminatedProjectItem = Annotated[
    PartDefn | FiducialDefn | BoardDefn | ScriptDefn | Board, Discriminator("kind")
]


class ProjectActions:
    def __init__(self, project: Project, registry: Registry) -> None:
        super().__init__()
        self.project = project
        self.registry = registry

        self._on_item_updated = Emitter[ProjectItem]()
        self.on_item_updated: Event[ProjectItem] = self._on_item_updated.event
        self._on_item_removed = Emitter[ULID]()
        self.on_item_removed: Event[ULID] = self._on_item_removed.event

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

    def find_item(self, item_ulid: str | ULID) -> ProjectItem | None:
        ulid = ensure_ulid(item_ulid)
        for collection in (
            self.project.part_defns,
            self.project.fiducial_defns,
            self.project.board_defns,
            self.project.script_defns,
            self.project.boards,
        ):
            item = collection.get(ulid, None)
            if item is not None:
                return item
        return None

    def update_item(self, item: ProjectItem):
        collection = self._collection_for(item)
        collection[item.ulid] = cast(Any, item)
        self._on_item_updated.fire(item)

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

        self._on_item_removed.fire(ulid)
