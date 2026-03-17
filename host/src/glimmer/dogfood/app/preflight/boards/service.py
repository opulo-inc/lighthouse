# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Final, override

from glimmer.dogfood.app.job import Job
from glimmer.dogfood.app.managed_images.store import SupportsSaveImage
from glimmer.dogfood.app.preflight import fiducial
from glimmer.dogfood.app.preflight.check import CheckSavedDetails
from glimmer.dogfood.common import datastore

from .model import BoardCheck, BoardState, Check, State


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[datastore.IDatastore]
    images: Final[SupportsSaveImage]
    machine: Final[fiducial.IMachine]
    on_done: Final[Callable[[], None]] | None = None

    current_board: BoardService = field(init=False)

    def __post_init__(self):
        self.current_board = BoardService(
            store=self.store,
            images=self.images,
            machine=self.machine,
        )

    @property
    def current_fiducial(self) -> fiducial.Service:
        return self.current_board.current_fiducial

    def get(self) -> Check:
        with self.store.reader() as s:
            return s.get(Check)

    def start(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            if check.state == State.INITIAL:
                check = self.start_checking()

            s.save(check)

            return check

    def start_checking(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)
            check.start_checking_boards()
            s.save(check)
            return check

    def skip(self):
        with self.store.writer() as s:
            check = s.get(Check)
            check.skip()
            s.save(check)

        if self.on_done is not None:
            self.on_done()

        return check

    def confirm(self):
        with self.store.writer() as s:
            check = s.get(Check)
            check.confirm()
            s.save(check)

        if self.on_done is not None:
            self.on_done()

        return check


@dataclass(kw_only=True, slots=True)
class BoardService:
    store: Final[datastore.IDatastore]
    images: Final[SupportsSaveImage]
    machine: Final[fiducial.IMachine]
    on_done: Final[Callable[[], None]] | None = None

    current_fiducial: fiducial.Service = field(init=False)

    def __post_init__(self):
        self.current_fiducial = fiducial.Service(
            store=_create_fiducial_store(self.store),
            images=self.images,
            machine=self.machine,
        )

    def get(self) -> BoardCheck | None:
        with self.store.reader() as s:
            check = s.get(Check)
            return check.current_board

    def start(self) -> BoardCheck:
        with self.store.writer() as s:
            check = s.get(Check)
            board = check.expect_current_board

            if board.state == BoardState.INITIAL:
                return self.start_checking()

            return board

    def start_checking(self):
        with self.store.writer() as s:
            check = s.get(Check)
            board = check.expect_current_board

            board.start_checking_fiducials()

            s.save(check)
            return board

    def skip(self):
        with self.store.writer() as s:
            check = s.get(Check)
            board = check.expect_current_board

            board.skip()

            s.save(check)
            return board

    def confirm(self):
        with self.store.writer() as s:
            job = s.get(Job)
            check = s.get(Check)
            board = check.expect_current_board

            board.confirm()

            s.save(check)
            s.save(job)

            return board


def _create_fiducial_store(parent: datastore.IDatastore) -> datastore.Hookable:
    return datastore.Hookable(
        parent=parent,
        hooks=_FiducialStoreHooks(),
    )


# NOTE: TODO: This is the same idea behind `_check_store` - create a slice of the store so that `fiducial.Service`
# can operate as if `fiducial.Check` is a top-level model in the datastore, even though it's nested under
# `preflight.boards.current_board.current_fiducial`. I don't *love* this approach but it works well enough for the
# time being. An alternative would be to pull the fiducial module into this module, and have fiducial just be a
# sub-service of boards/board, but it would prevent us from easily re-using fiducial elsewhere (like for feeder setup).
class _FiducialStoreHooks(datastore.Hooks):
    @override
    def get(self, reader, model):
        if model is not fiducial.Check:
            return reader.get(model)

        check = reader.get(Check)
        current_board = check.current_board

        if current_board is None:
            raise datastore.DoesNotExistError(fiducial.Check)

        current_fiducial = current_board.current_fiducial
        if current_fiducial is None:
            raise datastore.DoesNotExistError(fiducial.Check)

        return current_fiducial

    @override
    def save(self, writer, value, *, details=None):
        if not isinstance(value, fiducial.Check):
            return writer.save(value, details=details)

        # Still notify the save event which should notify any listeners to fiducial changes.
        writer.notify_saved(value, details=CheckSavedDetails(check=value, details=details))
        return value
