# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Sequence
from contextlib import suppress
from typing import Final

from attr import dataclass

from glimmer.common.geometry import Angle, Vec2
from glimmer.common.schema import Schema
from glimmer.dogfood.app.preflight import fiducial
from glimmer.dogfood.app.preflight.check import Outcome, check_saved_stream
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.datastore import DoesNotExistError

from . import model as m
from .service import BoardService, Service


def create_controllers(*, create_service: Callable[[], Service]):
    yield Controller(
        create_service=create_service,
    )
    yield BoardController(
        create_service=create_service,
    )

    async def create_fiducial_saved_stream(transformer):
        def wrapped_transformer(check: m.Check):
            current_board = check.current_board
            if current_board is None:
                return None

            current_fiducial = current_board.current_fiducial
            if current_fiducial is None:
                return None

            return transformer(current_fiducial)

        store = create_service().store

        async for saved in check_saved_stream(
            store,
            m.Check,
            wrapped_transformer,
        ):
            if saved is not None:
                yield saved

    yield fiducial.rpc.Controller(
        create_service=lambda: create_service().current_board.current_fiducial,
        create_saved_stream=create_fiducial_saved_stream,
    )


@rpc.controller(prefix="preflight.boards")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    create_service: Final[Callable[[], Service]]

    @property
    def service(self) -> Service:
        return self.create_service()

    @rpc.notifier
    async def changed(self):
        yield await self.get()

        async for saved in check_saved_stream(
            store=self.service.store,
            check_type=m.Check,
            transformer=Check.from_model,
        ):
            yield saved

    @rpc.method
    async def get(self) -> Check | None:
        with suppress(DoesNotExistError):
            return Check.from_model(self.service.get())
        return None

    @rpc.method
    def start(self) -> Check:
        check = self.service.start()
        return Check.from_model(check)

    @rpc.method
    def start_checking(self) -> Check:
        check = self.service.start_checking()
        return Check.from_model(check)

    @rpc.method
    def skip(self) -> Check:
        check = self.service.skip()
        return Check.from_model(check)

    @rpc.method
    def confirm(self) -> Check:
        check = self.service.confirm()
        return Check.from_model(check)


@rpc.controller(prefix="preflight.board")
@dataclass(kw_only=True, slots=True, frozen=True)
class BoardController:
    create_service: Final[Callable[[], Service]]

    @property
    def service(self) -> BoardService:
        return self.create_service().current_board

    @rpc.notifier
    async def changed(self):
        yield await self.get()

        def transformer(check: m.Check):
            if (board := check.current_board) is None:
                return None
            return BoardCheck.from_model(board)

        async for saved in check_saved_stream(
            store=self.service.store,
            check_type=m.Check,
            transformer=transformer,
        ):
            yield saved

    @rpc.method
    async def get(self) -> BoardCheck | None:
        with suppress(DoesNotExistError):
            if (board := self.service.get()) is None:
                return None
            return BoardCheck.from_model(board)
        return None

    @rpc.method
    def start(self) -> BoardCheck:
        board = self.service.start()
        return BoardCheck.from_model(board)

    @rpc.method
    def start_checking(self) -> BoardCheck:
        board = self.service.start_checking()
        return BoardCheck.from_model(board)

    @rpc.method
    def skip(self) -> BoardCheck:
        board = self.service.skip()
        return BoardCheck.from_model(board)

    @rpc.method
    def confirm(self) -> BoardCheck:
        board = self.service.confirm()
        return BoardCheck.from_model(board)


class Check(Schema, frozen=True):
    state: m.State

    current_board: str | None
    boards: Sequence[BoardCheckWithoutFiducials]

    is_optional: bool
    is_all_boards_done: bool
    is_done: bool

    outcome: Outcome

    @classmethod
    def from_model(cls, check: m.Check):
        return cls(
            state=check.state,
            current_board=check.current_board.name if check.current_board else None,
            boards=[BoardCheckWithoutFiducials.from_model(check) for check in check.boards],
            is_optional=check.is_optional,
            is_all_boards_done=check.is_all_boards_done,
            is_done=check.is_done,
            outcome=check.outcome,
        )


class BoardCheckWithoutFiducials(Schema, frozen=True):
    name: str
    position: Vec2
    rotation: Angle
    state: m.BoardState

    num_fiducials: int

    is_optional: bool
    is_all_fiducials_done: bool
    is_ready_for_flight: bool
    has_calculated_pose: bool
    is_done: bool

    outcome: Outcome

    @classmethod
    def from_model(cls, check: m.BoardCheck):
        return cls(
            name=check.name,
            position=check.position,
            rotation=check.rotation,
            state=check.state,
            num_fiducials=len(check.fiducials),
            is_optional=check.is_optional,
            is_all_fiducials_done=check.is_all_fiducials_done,
            is_ready_for_flight=check.is_ready_for_flight,
            has_calculated_pose=check.calculated_pose is not None,
            is_done=check.is_done,
            outcome=check.outcome,
        )


class BoardCheck(Schema, frozen=True):
    name: str
    position: Vec2
    rotation: Angle

    state: m.BoardState
    current_fiducial: str | None
    fiducials: Sequence[fiducial.rpc.Check]

    is_optional: bool
    is_all_fiducials_done: bool
    is_ready_for_flight: bool
    has_calculated_pose: bool
    is_done: bool

    outcome: Outcome

    @classmethod
    def from_model(cls, check: m.BoardCheck):
        return cls(
            name=check.name,
            position=check.position,
            rotation=check.rotation,
            state=check.state,
            current_fiducial=check.current_fiducial.name if check.current_fiducial else None,
            fiducials=[fiducial.rpc.Check.from_model(fiducial_) for fiducial_ in check.fiducials],
            is_optional=check.is_optional,
            is_all_fiducials_done=check.is_all_fiducials_done,
            is_ready_for_flight=check.is_ready_for_flight,
            has_calculated_pose=check.calculated_pose is not None,
            is_done=check.is_done,
            outcome=check.outcome,
        )


BoardCheckWithoutFiducials.model_rebuild()
BoardCheck.model_rebuild()
Check.model_rebuild()
