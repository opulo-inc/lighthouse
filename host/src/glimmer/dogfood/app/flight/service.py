# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass
from typing import Final, override

from glimmer.common.statemachine import InvalidStateError, StateEnum

from .machine import IMachine
from .models import Board, BoardState, CancelReason, Flight, Placement, PlacementState, State
from .repository import ExclusiveContext, Repository


@dataclass(kw_only=True, slots=True)
class Service:
    flight: Final[Repository]
    machine: Final[IMachine]

    def get(self) -> Flight:
        return self.flight.get()

    def advance(self) -> AdvanceResult:
        with self.flight.exclusive() as context:
            flight = context.flight

            match flight.state:
                case State.NOT_STARTED:
                    # NOTE: Simple housekeeping methods like start/complete are called directly, since they aren't
                    # expected to be available directly to users of the service.
                    flight.start()
                    status = AdvanceStatus.STARTED_FLIGHT
                case State.COMPLETED | State.CANCELLED:
                    status = AdvanceStatus.FLIGHT_DONE
                case State.IN_PROGRESS if flight.is_all_boards_done:
                    flight.complete()
                    status = AdvanceStatus.COMPLETED_FLIGHT
                case State.IN_PROGRESS:
                    status = None

            if status is not None:
                return AdvanceResult(
                    flight=flight,
                    status=status,
                )

            board = flight.expect_current_board

            match board.state:
                case BoardState.NOT_STARTED:
                    board.start()
                    status = AdvanceStatus.STARTED_BOARD
                case BoardState.COMPLETED | BoardState.CANCELLED:
                    status = AdvanceStatus.BOARD_DONE
                case BoardState.IN_PROGRESS if board.is_all_placements_done:
                    board.complete()
                    status = AdvanceStatus.COMPLETED_BOARD
                case BoardState.IN_PROGRESS:
                    status = None

            if status is not None:
                return AdvanceResult(
                    flight=flight,
                    status=status,
                    board=board,
                )

            placement = flight.expect_current_placement

            match placement.state:
                case PlacementState.NOT_STARTED:
                    placement.start()
                    status = AdvanceStatus.STARTED_PLACEMENT
                case PlacementState.STARTED:
                    self._feed_locked(context, placement)
                    status = AdvanceStatus.FED_PLACEMENT
                case PlacementState.FED:
                    self._pick_locked(context, placement)
                    status = AdvanceStatus.PICKED_PLACEMENT
                case PlacementState.FEED_FAILED:
                    self._cancel_placement_locked(
                        context,
                        placement,
                        reason=CancelReason.FEED_FAILED,
                    )
                    status = AdvanceStatus.CANCELLED_PLACEMENT
                case PlacementState.PICKED:
                    self._align_locked(context, placement)
                    status = AdvanceStatus.ALIGNED_PLACEMENT
                case PlacementState.PICK_FAILED:
                    self._discard_locked(
                        context,
                        placement,
                        reason=CancelReason.PICK_FAILED,
                    )
                    status = AdvanceStatus.DISCARDED_PLACEMENT
                case PlacementState.ALIGNED:
                    self._place_locked(context, placement)
                    status = AdvanceStatus.PLACED_PLACEMENT
                case PlacementState.ALIGN_FAILED:
                    self._discard_locked(
                        context,
                        placement,
                        reason=CancelReason.ALIGN_FAILED,
                    )
                    status = AdvanceStatus.DISCARDED_PLACEMENT
                case PlacementState.PLACED:
                    placement.complete()
                    status = AdvanceStatus.COMPLETED_PLACEMENT
                case PlacementState.DISCARDED:
                    self._cancel_placement_locked(context, placement)
                    status = AdvanceStatus.CANCELLED_PLACEMENT
                case PlacementState.COMPLETED | PlacementState.CANCELLED:
                    # NOTE: These are transient states, they should not happen in practice, but we handle them anyway.
                    status = AdvanceStatus.PLACEMENT_DONE
                case _ as state:
                    # NOTE: Other transient states like FEEDING, PICKING, ALIGNING, PLACING, DISCARDING should not
                    # occur when using this service, as these states only occur during locked, exclusive operations.
                    msg = f"Unexpected transient placement state: {state}"
                    raise InvalidStateError(msg)

            return AdvanceResult(
                flight=flight,
                status=status,
                board=board,
                placement=placement,
            )

    def feed(self) -> Placement:
        with self.flight.exclusive() as context:
            placement = context.flight.expect_current_placement
            return self._feed_locked(context, placement)

    def _feed_locked(self, context: ExclusiveContext, placement: Placement) -> Placement:
        part = placement.part

        feeder_name = self.machine.feeder_name_for_part(part)

        placement.start_feeding(feeder_name=feeder_name)
        context.checkpoint()

        result = self.machine.feed(part=part)

        placement.finish_feeding(result=result)

        return placement

    def pick(self) -> Placement:
        with self.flight.exclusive() as context:
            placement = context.flight.expect_current_placement
            return self._pick_locked(context, placement)

    def _pick_locked(self, context: ExclusiveContext, placement: Placement) -> Placement:
        part, pick_position = placement.start_picking()
        context.checkpoint()

        result = self.machine.pick(
            part=part,
            pick_position=pick_position,
        )
        placement.finish_picking(result=result)

        return placement

    def align(self) -> Placement:
        with self.flight.exclusive() as context:
            placement = context.flight.expect_current_placement
            return self._align_locked(context, placement)

    def _align_locked(self, context: ExclusiveContext, placement: Placement) -> Placement:
        part, pose, detection_options = placement.start_aligning()
        context.checkpoint()

        result = self.machine.visual_align(
            part=part,
            pose=pose,
            detection_options=detection_options,
        )
        placement.finish_aligning(result=result)

        return placement

    def place(self) -> Placement:
        with self.flight.exclusive() as context:
            placement = context.flight.expect_current_placement
            return self._place_locked(context, placement)

    def _place_locked(self, context: ExclusiveContext, placement: Placement) -> Placement:
        part, pose = placement.start_placing()
        context.checkpoint()

        self.machine.place(
            part=part,
            pose=pose,
        )
        placement.finish_placing()

        return placement

    def discard(self, reason: CancelReason | None = None) -> Placement:
        with self.flight.exclusive() as context:
            placement = context.flight.expect_current_placement
            return self._discard_locked(context, placement, reason=reason)

    def _discard_locked(
        self,
        context: ExclusiveContext,
        placement: Placement,
        reason: CancelReason | None = None,
    ) -> Placement:
        part = placement.start_discarding(reason=reason)
        context.checkpoint()

        self.machine.discard(
            part=part,
        )
        placement.finish_discarding()

        return placement

    def cancel(self, *, discard_if_needed: bool = True) -> Flight:
        with self.flight.exclusive() as context:
            flight = context.flight

            if discard_if_needed:
                self._discard_and_cancel_current_placement(context)

            flight.cancel()

            return flight

    def cancel_board(self, board_name: str, *, discard_if_needed: bool = True) -> Board:
        with self.flight.exclusive() as context:
            board = context.flight.boards[board_name]
            return self._cancel_board_locked(
                context,
                board,
                discard_if_needed=discard_if_needed,
            )

    def cancel_current_board(self, *, discard_if_needed: bool = True) -> Board:
        with self.flight.exclusive() as context:
            board = context.flight.expect_current_board
            return self._cancel_board_locked(
                context,
                board,
                discard_if_needed=discard_if_needed,
            )

    def _cancel_board_locked(
        self,
        context: ExclusiveContext,
        board: Board,
        *,
        discard_if_needed: bool = True,
    ) -> Board:
        if discard_if_needed and board == context.flight.current_board:
            self._discard_and_cancel_current_placement(context)

        board.cancel()

        return board

    def cancel_placement(
        self,
        board_name: str,
        placement_name: str,
        *,
        discard_if_needed: bool = True,
    ) -> Placement:
        # TODO: If cancelling the current placement, discard if needed
        with self.flight.exclusive() as context:
            flight = context.flight
            board = flight.boards[board_name]
            placement = board.placements[placement_name]

            return self._cancel_placement_locked(
                context,
                placement,
                reason=CancelReason.OPERATOR,
                discard_if_needed=discard_if_needed,
            )

    def cancel_current_placement(
        self,
        *,
        discard_if_needed: bool = True,
    ) -> Placement:
        with self.flight.exclusive() as context:
            placement = context.flight.expect_current_placement
            return self._cancel_placement_locked(
                context,
                placement,
                discard_if_needed=discard_if_needed,
            )

    def _discard_and_cancel_current_placement(
        self,
        context: ExclusiveContext,
    ) -> Placement | None:
        placement = context.flight.current_placement

        if placement is None:
            return None

        return self._cancel_placement_locked(
            context,
            placement,
            discard_if_needed=True,
        )

    def _cancel_placement_locked(
        self,
        context: ExclusiveContext,
        placement: Placement,
        reason: CancelReason | None = None,
        *,
        discard_if_needed: bool = True,
    ) -> Placement:
        if discard_if_needed and placement.is_discardable:
            self._discard_locked(
                context,
                placement,
                reason=reason,
            )

        placement.cancel(reason=reason)

        return placement

    # TODO: Uncancel/reset?


class AdvanceStatus(StateEnum):
    NONE = enum.auto()
    STARTED_FLIGHT = enum.auto()
    STARTED_BOARD = enum.auto()
    STARTED_PLACEMENT = enum.auto()
    FED_PLACEMENT = enum.auto()
    PICKED_PLACEMENT = enum.auto()
    ALIGNED_PLACEMENT = enum.auto()
    PLACED_PLACEMENT = enum.auto()
    DISCARDED_PLACEMENT = enum.auto()
    CANCELLED_PLACEMENT = enum.auto()
    COMPLETED_PLACEMENT = enum.auto()
    COMPLETED_BOARD = enum.auto()
    COMPLETED_FLIGHT = enum.auto()
    PLACEMENT_DONE = enum.auto()
    BOARD_DONE = enum.auto()
    FLIGHT_DONE = enum.auto()


@dataclass(kw_only=True, slots=True, frozen=True)
class AdvanceResult:
    flight: Final[Flight]
    status: Final[AdvanceStatus]
    board: Final[Board | None] = None
    placement: Final[Placement | None] = None

    @override
    def __eq__(self, value: object | AdvanceResultComparable) -> bool:
        match value:
            case AdvanceResult():
                return self.status == value.status and self.board == value.board and self.placement == value.placement
            case AdvanceStatus():
                return self.status == value
            case (AdvanceStatus() as status, Board() as board):
                return self.status == status and self.board == board
            case (AdvanceStatus() as status, Placement() as placement):
                return self.status == status and self.placement == placement
            case (AdvanceStatus() as status, str() as board_name):
                return self.status == status and self.board is not None and self.board.job.name == board_name
            case (AdvanceStatus() as status, str() as board_name, str() as placement_name):
                return (
                    self.status == status
                    and self.placement is not None
                    and self.placement.board.job.name == board_name
                    and self.placement.job.name == placement_name
                )
            case _:
                raise NotImplementedError()

    @override
    def __hash__(self) -> int:
        return hash((self.status, self.board, self.placement))


type AdvanceResultComparable = (
    AdvanceResult | AdvanceStatus | tuple[AdvanceStatus, Board | Placement | str] | tuple[AdvanceStatus, str, str]
)
