# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Any

from blinker import Signal
from pydantic import Field
from ulid import ULID

from ._base import CURRENT_FORMAT_VERSION, BaseModel, RegistryTrackedModel
from ._registry import HasULID, Registry, ensure_ulid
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


class ProjectActions:
    def __init__(self, project: Project) -> None:
        super().__init__()
        self.project = project

        self.part_defn_updated = Signal()
        self.part_defn_removed = Signal()
        self.fiducial_defn_updated = Signal()
        self.fiducial_defn_removed = Signal()
        self.board_defn_updated = Signal()
        self.board_defn_removed = Signal()
        self.script_defn_updated = Signal()
        self.script_defn_removed = Signal()
        self.board_updated = Signal()
        self.board_removed = Signal()

    def _update[T: HasULID](self, item: T, collection: dict[ULID, T], signal: Signal):
        collection[item.ulid] = item
        _ = signal.send(self, defn=item)

    def _remove(self, item_ulid: str | ULID, collection: dict[ULID, Any], signal: Signal):
        ulid = ensure_ulid(item_ulid)
        _ = collection.pop(ulid, None)
        Registry.current().remove(ulid)
        _ = signal.send(self, ulid=ulid)

    def update_part_defn(self, defn: PartDefn):
        self._update(defn, self.project.part_defns, self.part_defn_updated)

    def remove_part_defn(self, defn_ulid: str | ULID):
        self._remove(defn_ulid, self.project.part_defns, self.part_defn_removed)

    def update_fiducial_defn(self, defn: FiducialDefn):
        self._update(defn, self.project.fiducial_defns, self.fiducial_defn_updated)

    def remove_fiducial_defn(self, defn_ulid: str | ULID):
        self._remove(defn_ulid, self.project.fiducial_defns, self.fiducial_defn_removed)

    def update_board_defn(self, defn: BoardDefn):
        self._update(defn, self.project.board_defns, self.board_defn_updated)

    def remove_board_defn(self, defn_ulid: str | ULID):
        self._remove(defn_ulid, self.project.board_defns, self.board_defn_removed)

    def update_script_defn(self, defn: ScriptDefn):
        self._update(defn, self.project.script_defns, self.script_defn_updated)

    def remove_script_defn(self, defn_ulid: str | ULID):
        self._remove(defn_ulid, self.project.script_defns, self.script_defn_removed)

    def update_board(self, board: Board):
        self._update(board, self.project.boards, self.board_updated)

    def remove_board(self, board_ulid: str | ULID):
        self._remove(board_ulid, self.project.boards, self.board_removed)
