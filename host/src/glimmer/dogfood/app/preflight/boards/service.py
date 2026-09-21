# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Emitter, Listen
from glimmer.dogfood.app import job as jobpkg
from glimmer.dogfood.app import managed_images
from glimmer.dogfood.app.preflight import fiducial
from glimmer.dogfood.common import store

from .model import BoardCheck, BoardState, Check, State

IStore = store.singleton.IStore[Check]


class IReadOnlyBoardService(Protocol):
    def get(self) -> BoardCheck | None: ...


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[Check]]
    current_board: Final[IReadOnlyBoardService]

    @property
    def current_fiducial(self) -> fiducial.IReadOnlyService: ...

    def get(self) -> Check: ...


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[IStore]
    machine: Final[fiducial.IMachine]
    job: Final[jobpkg.Service]
    images: Final[managed_images.IWriter]

    on_changed: Final[Emitter[Check]] = field(default_factory=Emitter)
    on_done: Final[Emitter[Check]] = field(default_factory=Emitter)

    current_board: BoardService = field(init=False)

    def __post_init__(self):
        self.current_board = BoardService(parent=self)
        self.current_board.on_done(self._handle_board_done)

    @property
    def current_fiducial(self) -> fiducial.Service:
        return self.current_board.current_fiducial

    def get(self) -> Check:
        return self.store.get()

    def save(self, check: Check):
        self.store.save(check)
        self.on_changed.emit(check)

    @contextmanager
    def _mut(self) -> Generator[Check]:
        check = self.get()

        def notify():
            self.save(check)

        yield check

        notify()

    def start(self) -> Check:
        with self._mut() as check:
            if check.state == State.INITIAL:
                self.start_checking()
            return check

    def start_checking(self) -> Check:
        with self._mut() as check:
            check.start_checking_boards()
            return check

    def _handle_board_done(self, board: BoardCheck):
        with self._mut() as (check):
            check.handle_board_done(board)

    def skip(self):
        with self._mut() as check:
            check.skip()

        self.on_done.emit(check)

        return check

    def confirm(self):
        with self._mut() as check:
            check.confirm()

        self.on_done.emit(check)

        return check


@dataclass(kw_only=True, slots=True)
class BoardService:
    parent: Final[Service]

    current_fiducial: fiducial.Service = field(init=False)

    on_done: Final[Emitter[BoardCheck]] = field(default_factory=Emitter)

    def __post_init__(self):
        self.current_fiducial = fiducial.Service(
            store=_create_fiducial_store(self.parent.store),
            machine=self.parent.machine,
            images=self.parent.images,
        )
        self.current_fiducial.on_done(self._handle_fiducial_done)

    def get(self) -> BoardCheck | None:
        return self.parent.get().current_board

    @contextmanager
    def _mut(self) -> Generator[tuple[BoardCheck, Callable[[], None]]]:
        check = self.parent.get()
        current_board = check.expect_current_board

        def notify():
            self.parent.store.save(check)
            self.parent.on_changed.emit(check)

        yield current_board, notify

        notify()

    def start(self) -> BoardCheck:
        with self._mut() as (board, _):
            if board.state == BoardState.INITIAL:
                return self.start_checking()

            return board

    def start_checking(self):
        with self._mut() as (board, _):
            board.start_checking_fiducials()
            return board

    def _handle_fiducial_done(self, fiducial_: fiducial.Check):
        with self._mut() as (board, _):
            board.handle_fiducial_done(fiducial_)

    def skip(self):
        with self._mut() as (board, _):
            board.skip()
            self.on_done.emit(board)
            return board

    def confirm(self):
        job = self.parent.job.get()
        check = self.parent.get()
        board = check.expect_current_board

        board.confirm()
        self.on_done.emit(board)

        self.parent.save(check)
        self.parent.job.update(job)

        return board


def _create_fiducial_store(parent: IStore):
    def to_child(check: Check) -> fiducial.Check:
        if (board := check.current_board) is None:
            raise store.DoesNotExistError(fiducial.Check)
        if (current_fiducial := board.current_fiducial) is None:
            raise store.DoesNotExistError(fiducial.Check)
        return current_fiducial

    def to_parent(check: Check, child: fiducial.Check):
        if (board := check.current_board) is None:
            raise store.DoesNotExistError(fiducial.Check)
        if child not in board.fiducials:
            msg = "fiducial is not part of the current board"
            raise store.DoesNotExistError(msg)

    return store.singleton.ChildStore(
        parent=parent,
        to_child=to_child,
        to_parent=to_parent,
    )
