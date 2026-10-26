# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from typing import Final

from attr import dataclass

from glimmer.common.geometry import Angle, Vec2
from glimmer.common.schema import Schema
from glimmer.dogfood.app.checks import StepOutcome
from glimmer.dogfood.app.preflight import fiducial
from glimmer.dogfood.common import rpc

from . import model as m
from .service import BoardService, Service


def setup(
    rpcsvc: rpc.IService,
    svc: Service,
    prefix: str | None = None,
):
    rpcsvc.register(
        Controller(
            rpcsvc=rpcsvc,
            svc=svc,
            prefix=prefix,
        ),
        prefix=prefix,
    )
    rpcsvc.register(
        BoardController(
            rpcsvc=rpcsvc,
            svc=svc,
            prefix=prefix,
        ),
        prefix=prefix,
    )
    rpcsvc.register(
        fiducial.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=svc.current_fiducial,
            prefix=prefix,
        ),
        prefix=prefix,
    )


@rpc.controller(prefix="boards")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    prefix: Final[str | None] = None
    rpcsvc: Final[rpc.IService]
    svc: Final[Service]

    def __post_init__(self):
        def notify_changed(check: m.Check):
            self.rpcsvc.notify(
                rpc.join_prefix("boards"),
                Check.from_model(check),
            )

        self.svc.on_changed(notify_changed)

    @rpc.method
    async def get(self) -> Check:
        return Check.from_model(self.svc.get())

    @rpc.method
    def start(self) -> Check:
        check = self.svc.start()
        return Check.from_model(check)

    @rpc.method
    def start_checking(self) -> Check:
        check = self.svc.start_checking()
        return Check.from_model(check)

    @rpc.method
    def skip(self) -> Check:
        check = self.svc.skip()
        return Check.from_model(check)

    @rpc.method
    def confirm(self) -> Check:
        check = self.svc.confirm()
        return Check.from_model(check)


@rpc.controller(prefix="board")
@dataclass(kw_only=True, slots=True, frozen=True)
class BoardController:
    prefix: Final[str | None] = None
    rpcsvc: Final[rpc.IService]
    svc: Final[Service]

    @property
    def boardsvc(self) -> BoardService:
        return self.svc.current_board

    def __post_init__(self):
        def notify_changed(check: m.Check):
            board = check.current_board
            self.rpcsvc.notify(
                rpc.join_prefix("boards"),
                BoardCheck.from_model(board) if board is not None else None,
            )

        self.svc.on_changed(notify_changed)

    @rpc.method
    async def get(self) -> BoardCheck | None:
        if (board := self.boardsvc.get()) is None:
            return None
        return BoardCheck.from_model(board)

    @rpc.method
    def start(self) -> BoardCheck:
        board = self.boardsvc.start()
        return BoardCheck.from_model(board)

    @rpc.method
    def start_checking(self) -> BoardCheck:
        board = self.boardsvc.start_checking()
        return BoardCheck.from_model(board)

    @rpc.method
    def skip(self) -> BoardCheck:
        board = self.boardsvc.skip()
        return BoardCheck.from_model(board)

    @rpc.method
    def confirm(self) -> BoardCheck:
        board = self.boardsvc.confirm()
        return BoardCheck.from_model(board)


class Check(Schema, frozen=True):
    state: m.State

    current_board: str | None
    boards: Sequence[BoardCheckWithoutFiducials]

    is_optional: bool
    is_all_boards_done: bool
    is_done: bool

    outcome: StepOutcome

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

    outcome: StepOutcome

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

    outcome: StepOutcome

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
