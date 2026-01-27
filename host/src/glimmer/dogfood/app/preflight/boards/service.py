# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, override

from glimmer.common.change_notifier import ChangeNotifier
from glimmer.dogfood.app import job
from glimmer.dogfood.app.managed_images import ImageSaver
from glimmer.dogfood.app.preflight import check, fiducial

from .model import BoardCheck, BoardState, Check, State

type Repository = check.IRepository[Check]
type ExclusiveContext = check.ExclusiveContext[Check]


@dataclass(kw_only=True, slots=True)
class Service:
    check: Final[Repository]
    job: Final[job.IRepository]
    machine: Final[fiducial.IMachine]
    image_saver: Final[ImageSaver | None] = None
    on_done: Final[Callable[[], None]] | None = None

    current_board: BoardService = field(init=False)

    def __post_init__(self):
        self.current_board = BoardService(
            check=self.check,
            job=self.job,
            machine=self.machine,
            image_saver=self.image_saver,
        )

    @property
    def current_fiducial(self) -> fiducial.Service:
        return self.current_board.current_fiducial

    def get(self) -> Check | None:
        return self.check.optional()

    def start(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            if check.state == State.INITIAL:
                check = self._start_checking_locked(ctx)

            return check

    def start_checking(self) -> Check:
        with self.check.exclusive() as ctx:
            return self._start_checking_locked(ctx)

    def _start_checking_locked(self, ctx: ExclusiveContext) -> Check:
        check = ctx.check

        check.start_checking_boards()

        return check

    def skip(self):
        with self.check.exclusive() as ctx:
            check = ctx.check
            check.skip()

        if self.on_done is not None:
            self.on_done()

        return check

    def confirm(self):
        with self.check.exclusive() as ctx:
            check = ctx.check
            check.confirm()

        if self.on_done is not None:
            self.on_done()

        return check


@dataclass(kw_only=True, slots=True)
class BoardService:
    check: Final[Repository]
    job: Final[job.IRepository]
    machine: Final[fiducial.IMachine]
    image_saver: Final[ImageSaver | None] = None
    on_done: Final[Callable[[], None]] | None = None

    current_fiducial: fiducial.Service = field(init=False)

    def __post_init__(self):
        self.current_fiducial = fiducial.Service(
            check=_FiducialRepository(
                self.check,
            ),
            machine=self.machine,
            image_saver=self.image_saver,
        )

    def get(self) -> BoardCheck | None:
        if (check := self.check.optional()) is None:
            return None
        return check.current_board

    def start(self) -> BoardCheck:
        with self.check.exclusive() as ctx:
            return self._start_locked(ctx)

    def _start_locked(self, ctx):
        board = ctx.check.expect_current_board

        if board.state == BoardState.INITIAL:
            return self._start_checking_locked(ctx)

        return board

    def start_checking(self):
        with self.check.exclusive() as ctx:
            return self._start_checking_locked(ctx)

    def _start_checking_locked(self, ctx: ExclusiveContext) -> BoardCheck:
        board = ctx.check.expect_current_board
        board.start_checking_fiducials()
        return board

    def skip(self):
        with self.check.exclusive() as ctx:
            board = ctx.check.expect_current_board
            board.skip()

        return board

    def confirm(self):
        with self.check.exclusive() as ctx:
            board = ctx.check.expect_current_board
            board.confirm()

        self.job.save()

        return board


@dataclass
class _FiducialRepository(ChangeNotifier, check.IRepository[fiducial.Check]):
    boards: Final[Repository]

    @override
    def optional(self):
        if (boards := self.boards.optional()) is None:
            return None
        if (board := boards.current_board) is None:
            return None
        return board.current_fiducial

    @override
    def get(self):
        boards = self.boards.get()
        board = boards.expect_current_board
        return board.expect_current_fiducial

    @override
    @contextmanager
    def exclusive(self):
        with self.boards.exclusive() as boards_context:
            value = self.get()

            context = check.ExclusiveContext(
                check=value,
                checkpoint=boards_context.checkpoint,
            )

            yield context
