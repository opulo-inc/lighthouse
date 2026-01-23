# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final, override

from glimmer.common.change_notifier import ChangeNotifier
from glimmer.dogfood.app import job
from glimmer.dogfood.app.managed_images import ImageSaver
from glimmer.dogfood.app.preflight import fiducial
from glimmer.dogfood.app.preflight.check_repository import ICheckRepository

from .model import BoardCheck, BoardState, Check, State

type Repository = ICheckRepository[Check]


@dataclass(kw_only=True, slots=True)
class Service:
    check: Final[Repository]
    job: Final[job.IRepository]
    machine: Final[fiducial.IMachine]
    image_saver: Final[ImageSaver | None] = None
    on_done: Final[Callable[[], None]] | None = None

    def start(self):
        check = self.check.get()

        if check.state == State.INITIAL:
            self.start_checking()

        return check

    def start_checking(self):
        check = self.check.get()

        check.start_checking_boards()

        self.check.save()

        self.advance()

        return check

    @property
    def current_board(self) -> BoardService | None:
        check = self.check.get()
        if not check.is_checking_boards:
            return None

        board_check = check.current_board

        if board_check is None:
            return None

        service = BoardService(
            boards=self.check,
            job=self.job,
            board=board_check,
            machine=self.machine,
            image_saver=self.image_saver,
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
        check = self.check.get()
        check.skip()
        self.check.save()
        self._notify_done()
        return check

    def confirm(self):
        check = self.check.get()
        check.confirm()
        self.check.save()
        self._notify_done()
        return check

    def _notify_done(self):
        if self.on_done is not None:
            self.on_done()


@dataclass(kw_only=True, slots=True)
class BoardService:
    board: Final[BoardCheck]
    boards: Final[Repository]
    job: Final[job.IRepository]
    machine: Final[fiducial.IMachine]
    image_saver: Final[ImageSaver | None] = None
    on_done: Final[Callable[[], None]] | None = None

    def start(self) -> BoardCheck:
        if self.board.state == BoardState.INITIAL:
            return self.start_checking()
        return self.board

    def start_checking(self) -> BoardCheck:
        self.board.start_checking_fiducials()
        self.boards.save()
        return self.board

    @property
    def current_fiducial(self) -> fiducial.Service | None:
        check = self.board

        if not check.is_checking_fiducials:
            return None

        fiducial_ = check.current_fiducial

        if fiducial_ is None:
            return None

        service = fiducial.Service(
            check=_FiducialRepository(
                self.boards,
                fiducial_,
            ),
            machine=self.machine,
            image_saver=self.image_saver,
        )

        return service

    def skip(self):
        self.board.skip()
        self.boards.save()
        self._notify_done()
        return self.board

    def confirm(self):
        self.board.confirm()
        self.boards.save()
        self.job.save()
        self._notify_done()
        return self.board

    def _notify_done(self):
        if self.on_done is not None:
            self.on_done()


@dataclass
class _FiducialRepository(ChangeNotifier, ICheckRepository):
    _parent: Final[ICheckRepository[Check]]
    _fiducial: Final[fiducial.Check]

    @override
    def get(self):
        return self._fiducial

    @override
    def save(self) -> None:
        self._parent.save()
        self.notify_listeners()
