# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass
from typing import Final, override

from glimmer.common.statemachine import InvalidStateError, StateEnum

from .machine import IMachine
from .models import Board, BoardState, Flight, Placement, PlacementState, State
from .repository import ExclusiveContext, Repository


@dataclass(kw_only=True, slots=True)
class Service:
    flight: Final[Repository]
    machine: Final[IMachine]

    def get(self) -> Flight:
        return self.flight.get()

    def advance(self) -> tuple[Flight, AdvanceResult]:
        with self.flight.exclusive() as context:
            flight = context.flight

            match flight.state:
                case State.NOT_STARTED:
                    # NOTE: Simple housekeeping methods like start/complete are called directly, since they aren't
                    # expected to be available directly to users of the service.
                    flight.start()
                    return flight, AdvanceResult(
                        status=AdvanceStatus.STARTED_FLIGHT,
                    )
                case State.COMPLETED | State.CANCELLED:
                    return flight, AdvanceResult(
                        status=AdvanceStatus.FLIGHT_DONE,
                    )
                case State.IN_PROGRESS if flight.is_all_boards_done:
                    flight.complete()
                    return flight, AdvanceResult(
                        status=AdvanceStatus.COMPLETED_FLIGHT,
                    )
                case State.IN_PROGRESS:
                    pass

            board = flight.expect_current_board

            match board.state:
                case BoardState.NOT_STARTED:
                    board.start()
                    return flight, AdvanceResult(
                        status=AdvanceStatus.STARTED_BOARD,
                        board=board,
                    )
                case BoardState.COMPLETED | BoardState.CANCELLED:
                    # NOTE: These are transient states, they should not happen in practice, but we handle them anyway.
                    return flight, AdvanceResult(
                        status=AdvanceStatus.BOARD_DONE,
                        board=board,
                    )
                case BoardState.IN_PROGRESS if board.is_all_placements_done:
                    board.complete()
                    return flight, AdvanceResult(
                        status=AdvanceStatus.COMPLETED_BOARD,
                        board=board,
                    )
                case BoardState.IN_PROGRESS:
                    pass

            placement = flight.expect_current_placement

            match placement.state:
                case PlacementState.NOT_STARTED:
                    placement.start()
                    return flight, AdvanceResult(
                        status=AdvanceStatus.STARTED_PLACEMENT,
                        placement=placement,
                    )
                case PlacementState.STARTED:
                    self._feed_locked(context, placement)
                    return flight, AdvanceResult(
                        status=AdvanceStatus.FED_PLACEMENT,
                        placement=placement,
                    )
                case PlacementState.FED:
                    self._pick_locked(context, placement)
                    return flight, AdvanceResult(
                        status=AdvanceStatus.PICKED_PLACEMENT,
                        placement=placement,
                    )
                case PlacementState.FEED_FAILED:
                    self._cancel_placement_locked(context, placement)
                    return flight, AdvanceResult(
                        status=AdvanceStatus.CANCELLED_PLACEMENT,
                        placement=placement,
                    )
                case PlacementState.PICKED:
                    self._align_locked(context, placement)
                    return flight, AdvanceResult(
                        status=AdvanceStatus.ALIGNED_PLACEMENT,
                        placement=placement,
                    )
                case PlacementState.PICK_FAILED:
                    self._discard_locked(context, placement)
                    return flight, AdvanceResult(
                        status=AdvanceStatus.DISCARDED_PLACEMENT,
                        placement=placement,
                    )
                case PlacementState.ALIGNED:
                    self._place_locked(context, placement)
                    return flight, AdvanceResult(
                        status=AdvanceStatus.PLACED_PLACEMENT,
                        placement=placement,
                    )
                case PlacementState.ALIGN_FAILED:
                    self._discard_locked(context, placement)
                    return flight, AdvanceResult(
                        status=AdvanceStatus.DISCARDED_PLACEMENT,
                        placement=placement,
                    )
                case PlacementState.PLACED:
                    placement.complete()
                    return flight, AdvanceResult(
                        status=AdvanceStatus.COMPLETED_PLACEMENT,
                        placement=placement,
                    )
                case PlacementState.DISCARDING:
                    self._cancel_placement_locked(context, placement)
                    return flight, AdvanceResult(
                        status=AdvanceStatus.CANCELLED_PLACEMENT,
                        placement=placement,
                    )
                case PlacementState.COMPLETED | PlacementState.CANCELLED:
                    # NOTE: These are transient states, they should not happen in practice, but we handle them anyway.
                    return flight, AdvanceResult(
                        status=AdvanceStatus.PLACEMENT_DONE,
                        placement=placement,
                    )
                case _ as state:
                    # NOTE: Other transient states like FEEDING, PICKING, ALIGNING, PLACING, DISCARDING should not
                    # occur when using this service, as these states only occur during locked, exclusive operations.
                    msg = f"Unexpected transient placement state: {state}"
                    raise InvalidStateError(msg)

        return AdvanceResult(
            status=AdvanceStatus.FLIGHT_DONE,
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

    def discard(self) -> Placement:
        with self.flight.exclusive() as context:
            placement = context.flight.expect_current_placement
            return self._discard_locked(context, placement)

    def _discard_locked(self, context: ExclusiveContext, placement: Placement) -> Placement:
        part = placement.start_discarding()
        context.checkpoint()

        self.machine.discard(
            part=part,
        )
        placement.finish_discarding()

        return placement

    def cancel_board(self, board_name: str) -> Board:
        with self.flight.exclusive() as context:
            board = context.flight.boards[board_name]
            board.cancel()
            return board

    def cancel_current_board(self) -> Board:
        with self.flight.exclusive() as context:
            board = context.flight.expect_current_board
            board.cancel()
            return board

    def cancel(self) -> Flight:
        with self.flight.exclusive() as context:
            flight = context.flight
            flight.cancel()
            return flight

    def cancel_placement(self, board_name: str, placement_name: str) -> Placement:
        with self.flight.exclusive() as context:
            flight = context.flight
            board = flight.boards[board_name]
            placement = board.placements[placement_name]

            self._cancel_placement_locked(context, placement)

            return placement

    def cancel_current_placement(self) -> Placement:
        with self.flight.exclusive() as context:
            placement = context.flight.expect_current_placement
            return self._cancel_placement_locked(context, placement)

    def _cancel_placement_locked(self, context: ExclusiveContext, placement: Placement) -> Placement:
        placement.cancel()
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
    status: Final[AdvanceStatus]
    board: Final[Board | None] = None
    placement: Final[Placement | None] = None

    @override
    def __eq__(self, value: object) -> bool:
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
