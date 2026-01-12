# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final, override

from glimmer.common.change_notifier import ChangeNotifier
from glimmer.dogfood2.app import job
from glimmer.dogfood2.app.preflight import fiducial
from glimmer.dogfood2.app.preflight.check_repository import ICheckRepository

from .model import BoardCheck, BoardState, Check, State


@dataclass(kw_only=True, slots=True)
class Service:
    repository: Final[ICheckRepository[Check]]
    job: Final[job.IRepository]
    machine: Final[fiducial.IMachine]
    on_done: Final[Callable[[], None]] | None = None

    def start(self):
        check = self.repository.get()

        if check.state == State.INITIAL:
            self.start_checking()

    def start_checking(self):
        check = self.repository.get()
        check.start_checking_boards()
        self.repository.save()
        self.advance()

    @property
    def current_board(self) -> BoardService | None:
        check = self.repository.get()
        if not check.is_checking_boards:
            return None

        board_check = check.current_board

        if board_check is None:
            return None

        service = BoardService(
            repository=self.repository,
            job=self.job,
            board=board_check,
            machine=self.machine,
            on_done=self._handle_board_done,
        )

        return service

    @property
    def current_fiducial(self) -> fiducial.Service | None:
        current_board = self.current_board

        if current_board is None:
            return None

        return current_board.current_fiducial

    def _handle_board_done(self):
        self.advance()

    def advance(self) -> None | BoardService:
        current_board = self.current_board

        if current_board is None:
            return None

        current_board.start()

        return current_board

    def skip(self):
        check = self.repository.get()
        check.skip()
        self.repository.save()
        self._notify_done()

    def confirm(self):
        check = self.repository.get()
        check.confirm()
        self.repository.save()
        self._notify_done()

    def _notify_done(self):
        if self.on_done is not None:
            self.on_done()


@dataclass(kw_only=True, slots=True)
class BoardService:
    repository: Final[ICheckRepository[Check]]
    job: Final[job.IRepository]
    board: Final[BoardCheck]
    machine: Final[fiducial.IMachine]
    on_done: Final[Callable[[], None]] | None = None

    def start(self):
        if self.board.state == BoardState.INITIAL:
            self.start_checking()

    def start_checking(self):
        self.board.start_checking_fiducials()
        self.repository.save()

    @property
    def current_fiducial(self) -> fiducial.Service | None:
        check = self.board

        if not check.is_checking_fiducials:
            return None

        fiducial_ = check.current_fiducial

        if fiducial_ is None:
            return None

        service = fiducial.Service(
            repository=_FiducialRepository(
                self.repository,
                fiducial_,
            ),
            machine=self.machine,
        )

        return service

    def skip(self):
        self.board.skip()
        self.repository.save()
        self._notify_done()

    def confirm(self):
        self.board.confirm()
        self.repository.save()
        self.job.save()
        self._notify_done()

    def _notify_done(self):
        if self.on_done is not None:
            self.on_done()


@dataclass
class _FiducialRepository[T](ChangeNotifier, ICheckRepository):
    _parent: Final[ICheckRepository[Check]]
    _fiducial: Final[fiducial.Check]

    @override
    def get(self):
        return self._fiducial

    @override
    def save(self) -> None:
        self._parent.save()
        self.notify_listeners()
