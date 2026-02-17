# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, override

from glimmer.common.events import Event
from glimmer.dogfood.app.managed_images import ImageSaver
from glimmer.dogfood.app.preflight import check, fiducial
from glimmer.dogfood.common.store import NotFoundError

from .model import BoardCheck, BoardState, Check, State

type Store = check.IStore[Check]
type Session = check.ISession[Check]


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[Store]
    machine: Final[fiducial.IMachine]
    image_saver: Final[ImageSaver | None] = None
    on_done: Final[Callable[[], None]] | None = None

    current_board: BoardService = field(init=False)

    def __post_init__(self):
        self.current_board = BoardService(
            store=self.store,
            machine=self.machine,
            image_saver=self.image_saver,
        )

    @property
    def current_fiducial(self) -> fiducial.Service:
        return self.current_board.current_fiducial

    def get(self) -> Check:
        return self.store.check()

    def start(self) -> Check:
        with self.store.session() as session:
            check = session.check

            if check.state == State.INITIAL:
                check = self._start_checking_locked(session)

            return check

    def start_checking(self) -> Check:
        with self.store.session() as session:
            return self._start_checking_locked(session)

    def _start_checking_locked(self, session: Session) -> Check:
        check = session.check
        check.start_checking_boards()
        session.save_check()
        return check

    def skip(self):
        with self.store.session() as session:
            check = session.check
            check.skip()
            session.save_check()

        if self.on_done is not None:
            self.on_done()

        return check

    def confirm(self):
        with self.store.session() as session:
            check = session.check
            check.confirm()
            session.save_check()

        if self.on_done is not None:
            self.on_done()

        return check


@dataclass(kw_only=True, slots=True)
class BoardService:
    store: Final[Store]
    machine: Final[fiducial.IMachine]
    image_saver: Final[ImageSaver | None] = None
    on_done: Final[Callable[[], None]] | None = None

    current_fiducial: fiducial.Service = field(init=False)

    def __post_init__(self):
        self.current_fiducial = fiducial.Service(
            store=_FiducialStore(
                self.store,
            ),
            machine=self.machine,
            image_saver=self.image_saver,
        )

    def get(self) -> BoardCheck | None:
        return self.store.check().current_board

    def start(self) -> BoardCheck:
        with self.store.session() as session:
            return self._start_locked(session)

    def _start_locked(self, session: Session) -> BoardCheck:
        board = session.check.expect_current_board

        if board.state == BoardState.INITIAL:
            return self._start_checking_locked(session)

        return board

    def start_checking(self):
        with self.store.session() as session:
            return self._start_checking_locked(session)

    def _start_checking_locked(self, session: Session) -> BoardCheck:
        board = session.check.expect_current_board
        board.start_checking_fiducials()
        session.save_check()
        return board

    def skip(self):
        with self.store.session() as session:
            board = session.check.expect_current_board
            board.skip()
            session.save_check()

        return board

    def confirm(self):
        with self.store.session() as session:
            board = session.check.expect_current_board
            board.confirm()
            session.save_check()

            session.save_job()

        return board


# TODO: I don't like this, we should pull fiducial into boards and just have a single store/session. This is a bit of a
# hack to avoid doing that refactor right now.
@dataclass
class _FiducialStore(check.IStore[fiducial.Check]):
    parent: Final[Store]
    on_saved: Event[check.SavedEvent[fiducial.Check]] = field(init=False, default_factory=Event)

    def __post_init__(self):
        self.parent.on_saved.add_listener(self._handle_parent_saved)

    def _handle_parent_saved(self, event: check.SavedEvent[Check]) -> None:
        if (board := event.check.current_board) is None:
            return

        if (fiducial := board.current_fiducial) is None:
            return

        self.on_saved.emit(check.SavedEvent(check=fiducial))

    @override
    def check(self):
        check = self.parent.check()
        if (board := check.current_board) is None:
            raise NotFoundError()
        if (fiducial := board.current_fiducial) is None:
            raise NotFoundError()
        return fiducial

    @override
    @contextmanager
    def session(self):
        with self.parent.session() as session:
            yield _FiducialSession(parent=session, store=self)


@dataclass
class _FiducialSession(check.ISession[fiducial.Check]):
    parent: Final[Session]
    store: Final[_FiducialStore]

    @property
    @override
    def check(self) -> fiducial.Check:
        return self.store.check()

    @override
    def save_check(self) -> None:
        self.parent.save_check()

    @override
    def save_job(self) -> None:
        self.parent.save_job()
