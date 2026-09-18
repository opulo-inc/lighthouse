# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator, Sequence
from contextlib import contextmanager, suppress
from typing import Final

from attr import dataclass

from glimmer.common.geometry import Angle, Vec2
from glimmer.common.schema import Schema
from glimmer.dogfood.app.preflight import fiducial
from glimmer.dogfood.app.preflight.check import Outcome
from glimmer.dogfood.app.service_context import IServiceContext, create_child
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store import DoesNotExistError

from . import model as m
from .service import BoardService, IReadOnlyBoardService, IReadOnlyService, Service


def create_controllers(
    *,
    ctx: IServiceContext[Service],
    ro_ctx: IServiceContext[IReadOnlyService],
):
    yield Controller(ctx=ctx, ro_ctx=ro_ctx)
    yield BoardController(ctx=ctx, ro_ctx=ro_ctx)
    yield fiducial.rpc.Controller(
        ctx=create_child(ctx, lambda ctx: ctx.current_fiducial),
        ro_ctx=create_child(ro_ctx, lambda ctx: ctx.current_fiducial),
    )


@rpc.controller(prefix="preflight.boards")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    ctx: Final[IServiceContext[Service]]
    ro_ctx: Final[IServiceContext[IReadOnlyService]]

    @rpc.notifier
    def changed(self, notify):
        with self.ro_ctx() as svc:
            with suppress(DoesNotExistError):
                notify(Check.from_model(svc.get()))

            def handle_changed(check: m.Check):
                notify(Check.from_model(check))

            return svc.on_changed(handle_changed)

    @rpc.method
    async def get(self) -> Check | None:
        with self.ro_ctx() as svc, suppress(DoesNotExistError):
            return Check.from_model(svc.get())
        return None

    @rpc.method
    def start(self) -> Check:
        with self.ctx() as svc:
            check = svc.start()
        return Check.from_model(check)

    @rpc.method
    def start_checking(self) -> Check:
        with self.ctx() as svc:
            check = svc.start_checking()
        return Check.from_model(check)

    @rpc.method
    def skip(self) -> Check:
        with self.ctx() as svc:
            check = svc.skip()
        return Check.from_model(check)

    @rpc.method
    def confirm(self) -> Check:
        with self.ctx() as svc:
            check = svc.confirm()
        return Check.from_model(check)


@rpc.controller(prefix="preflight.board")
@dataclass(kw_only=True, slots=True, frozen=True)
class BoardController:
    ctx: Final[IServiceContext[Service]]
    ro_ctx: Final[IServiceContext[IReadOnlyService]]

    @contextmanager
    def _board_ro_svc(self) -> Generator[IReadOnlyBoardService]:
        with self.ro_ctx() as svc:
            yield svc.current_board

    @contextmanager
    def _board_svc(self) -> Generator[BoardService]:
        with self.ctx() as svc:
            yield svc.current_board

    @rpc.notifier
    def changed(self, notify):
        with self.ro_ctx() as svc:

            def to_schema(check: m.Check):
                if (board := check.current_board) is None:
                    return None
                return BoardCheck.from_model(board)

            with suppress(DoesNotExistError):
                notify(to_schema(svc.get()))

            def handle_changed(check: m.Check):
                notify(to_schema(check))

            return svc.on_changed(handle_changed)

    @rpc.method
    async def get(self) -> BoardCheck | None:
        with self._board_ro_svc() as svc, suppress(DoesNotExistError):
            if (board := svc.get()) is None:
                return None
            return BoardCheck.from_model(board)

    @rpc.method
    def start(self) -> BoardCheck:
        with self._board_svc() as svc:
            board = svc.start()
        return BoardCheck.from_model(board)

    @rpc.method
    def start_checking(self) -> BoardCheck:
        with self._board_svc() as svc:
            board = svc.start_checking()
        return BoardCheck.from_model(board)

    @rpc.method
    def skip(self) -> BoardCheck:
        with self._board_svc() as svc:
            board = svc.skip()
        return BoardCheck.from_model(board)

    @rpc.method
    def confirm(self) -> BoardCheck:
        with self._board_svc() as svc:
            board = svc.confirm()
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
