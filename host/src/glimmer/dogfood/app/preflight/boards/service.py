# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol, override

from glimmer.common.events import Event
from glimmer.dogfood.app import managed_images
from glimmer.dogfood.app.job import Job
from glimmer.dogfood.app.preflight import fiducial
from glimmer.dogfood.common import store as storepkg

from .model import BoardCheck, BoardState, Check, State


class IDatastore(Protocol):
    class RO(Protocol):
        job: Final[storepkg.singleton.IReader[Job]]
        check: Final[storepkg.singleton.IReader[Check]]

    class RW(Protocol):
        job: Final[storepkg.singleton.IWriter[Job]]
        check: Final[storepkg.singleton.IWriter[Check]]
        images: Final[managed_images.IWriter]

    @contextmanager
    def ro(self) -> Generator[RO]: ...

    @contextmanager
    def rw(self) -> Generator[RW]: ...


@dataclass(kw_only=True, slots=True, frozen=True)
class SavedEvent:
    check: Check


@dataclass(kw_only=True, slots=True)
class Service:
    datastore: Final[IDatastore]
    machine: Final[fiducial.IMachine]
    on_saved: Final[Event[SavedEvent]] = field(default_factory=Event)
    on_done: Final[Callable[[], None]] | None = None

    current_board: BoardService = field(init=False)

    def __post_init__(self):
        self.current_board = BoardService(
            datastore=self.datastore,
            machine=self.machine,
            on_saved=self.on_saved,
        )

    @property
    def current_fiducial(self) -> fiducial.Service:
        return self.current_board.current_fiducial

    def get(self) -> Check:
        with self.datastore.ro() as ds:
            return ds.check.get()

    @contextmanager
    def _mut(self) -> Generator[Check]:
        with self.datastore.rw() as ds:
            check = ds.check.get()

            def notify():
                ds.check.save(check)
                self.on_saved.emit(SavedEvent(check=check))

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

    def skip(self):
        with self._mut() as check:
            check.skip()

        if self.on_done is not None:
            self.on_done()

        return check

    def confirm(self):
        with self._mut() as check:
            check.confirm()

        if self.on_done is not None:
            self.on_done()

        return check


@dataclass(kw_only=True, slots=True)
class BoardService:
    datastore: Final[IDatastore]
    machine: Final[fiducial.IMachine]
    on_saved: Final[Event[SavedEvent]]

    current_fiducial: fiducial.Service = field(init=False)

    def __post_init__(self):
        self.current_fiducial = fiducial.Service(
            datastore=_FiducialDatastore(datastore=self.datastore),
            machine=self.machine,
        )

    def get(self) -> BoardCheck | None:
        with self.datastore.ro() as ds:
            return ds.check.get().current_board

    @contextmanager
    def _mut(self) -> Generator[tuple[BoardCheck, IDatastore.RW, Callable[[], None]]]:
        with self.datastore.rw() as ds:
            check = ds.check.get()
            current_board = check.expect_current_board

            def notify():
                ds.check.save(check)
                self.on_saved.emit(SavedEvent(check=check))

            yield current_board, ds, notify

            notify()

    def start(self) -> BoardCheck:
        with self._mut() as (board, _, _):
            if board.state == BoardState.INITIAL:
                return self.start_checking()

            return board

    def start_checking(self):
        with self._mut() as (board, _, _):
            board.start_checking_fiducials()
            return board

    def skip(self):
        with self._mut() as (board, _, _):
            board.skip()
            return board

    def confirm(self):
        with self._mut() as (_, ds, _):
            job = ds.job.get()
            check = ds.check.get()
            board = check.expect_current_board

            board.confirm()

            ds.check.save(check)
            ds.job.save(job)
            return board


@dataclass(frozen=True)
class _FiducialDatastore:
    datastore: IDatastore

    @dataclass(frozen=True)
    class RO:
        check: Final[storepkg.singleton.IReader[fiducial.Check]]

    @dataclass(frozen=True)
    class RW:
        check: Final[storepkg.singleton.IWriter[fiducial.Check]]
        images: Final[managed_images.IWriter]

    @dataclass(frozen=True)
    class _FiducialReader(storepkg.singleton.IReader[fiducial.Check]):
        parent: storepkg.singleton.IReader[Check]

        @override
        def get(self):
            if (board := self.parent.get().current_board) is None:
                raise storepkg.DoesNotExistError(fiducial.Check)
            if (current_fiducial := board.current_fiducial) is None:
                raise storepkg.DoesNotExistError(fiducial.Check)
            return current_fiducial

    @dataclass(frozen=True)
    class _FiducialWriter(_FiducialReader, storepkg.singleton.IWriter[fiducial.Check]):
        parent: storepkg.singleton.IWriter[Check]

        @override
        def save(self, value):
            check = self.parent.get()
            self.parent.save(check)
            return value

    @contextmanager
    def ro(self) -> Generator[RO]:
        with self.datastore.ro() as ds:
            yield self.RO(
                check=self._FiducialReader(
                    parent=ds.check,
                )
            )

    @contextmanager
    def rw(self) -> Generator[RW]:
        with self.datastore.rw() as ds:
            yield self.RW(
                check=self._FiducialWriter(
                    parent=ds.check,
                ),
                images=ds.images,
            )
