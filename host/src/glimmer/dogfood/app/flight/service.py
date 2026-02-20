# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry.angle import Angle
from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.result import Err, Ok
from glimmer.common.statemachine import InvalidStateError
from glimmer.dogfood.app.managed_images import ImageSaver
from glimmer.dogfood.common.store import NotFoundError

from .machine import IMachine
from .model import (
    Board,
    DetectionOptions,
    FailedReason,
    Flight,
    LastAction,
    LastActionType,
    MachineAlignResult,
    NextAction,
    NextActionType,
    Placement,
    operations,
)
from .store import ISession, IStore


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[IStore]
    machine: Final[IMachine]
    image_saver: Final[ImageSaver | None] = None

    def get(self) -> Flight:
        return self.store.flight()

    def peek(self) -> NextAction | None:
        with suppress(NotFoundError):
            return self.get().next_action
        return None

    def advance(self) -> Flight:
        with self.store.session() as session:
            self._advance_locked(session)
            session.save_flight()
            return session.flight

    def _advance_locked(self, session: ISession):
        flight = session.flight
        action = flight.next_action

        match action.type:
            case NextActionType.INVALID:
                msg = f"Can not advance from invalid state, got: {action.description}"
                raise InvalidStateError(msg)
            case NextActionType.TRANSIENT:
                msg = f"Can not advance from transient state, is it being concurrently modified? Got: {action.description}"
                raise InvalidStateError(msg)
            case NextActionType.START_FLIGHT:
                operations.start_flight(flight)
                return
            case NextActionType.FINISH_FLIGHT:
                operations.finish_flight(flight)
                return
            case NextActionType.NONE:
                flight.last_action = LastAction(type=LastActionType.FLIGHT_DONE)
                return
            case _:
                pass

        match action.type:
            case NextActionType.START_BOARD:
                operations.start_board(flight)
                return
            case NextActionType.FINISH_BOARD:
                operations.finish_board(flight)
                return
            case NextActionType.NEXT_BOARD:
                # TODO: Should this be handled any differently?
                return
            case _:
                pass

        match action.type:
            case NextActionType.START_PLACEMENT:
                operations.start_placement(flight)
                return
            case NextActionType.FEED:
                self.feed()
                return
            case NextActionType.PICK:
                self.pick()
                return
            case NextActionType.ALIGN:
                self.machine_align()
                return
            case NextActionType.PLACE:
                self.place()
                return
            case NextActionType.FAIL:
                self._fail_placement(
                    reason=action.failed_reason,
                )
                return
            case NextActionType.FINISH_PLACEMENT:
                operations.finish_placement(flight)
                return
            case NextActionType.NEXT_PLACEMENT:
                # TODO: Should this be handled any differently?
                return
            case NextActionType.TAKEOVER:
                msg = "Can not advance while awaiting operator action"
                raise InvalidStateError(msg)

        msg = f"Unexpected action in advance, got: {action.description}"
        raise InvalidStateError(msg)

    @contextmanager
    def _placement(self) -> Generator[tuple[Flight, Placement, Callable[[], None]]]:
        with self.store.session() as session:
            flight = session.flight
            placement = flight.expect_current_placement

            yield flight, placement, session.save_flight

    #
    # Feeding
    #

    def feed(self) -> Placement:
        with self._placement() as (flight, placement, save):
            part = placement.part

            feeder_name = self.machine.feeder_name_for_part(part)

            operations.start_feeding(flight, feeder_name=feeder_name)
            save()

            result = self.machine.feed(part=part)

            operations.finish_feeding(flight, result=result)
            save()

            return placement

    def retry_feed(self) -> Placement:
        with self._placement() as (flight, _, save):
            must_discard = operations.start_retry_feed(flight)

            save()

            if must_discard:
                self.discard()

            return self.feed()

    def takeover_feed(self) -> Placement:
        with self._placement() as (flight, placement, save):
            operations.takeover_feed(flight)
            save()
            return placement

    def confirm_fed(self) -> Placement:
        with self._placement() as (flight, placement, save):
            retry_pick = operations.confirm_fed(flight)
            save()

            if retry_pick:
                self.retry_pick()

            return placement

    def abandon_feed(self) -> Placement:
        with self._placement() as (flight, placement, save):
            operations.abandon_feed(flight)
            save()
            return placement

    #
    # Picking
    #

    def pick(self) -> Placement:
        with self._placement() as (flight, placement, save):
            info = operations.start_picking(flight)
            save()

            result = self.machine.pick(
                part=info.part,
                pick_position=info.pick_position,
            )

            operations.finish_picking(flight, result)
            save()

            return placement

    def retry_pick(self) -> Placement:
        with self._placement() as (flight, _, save):
            must_discard = operations.start_retry_pick(flight)
            save()

            if must_discard:
                self.discard()

            return self.pick()

    def takeover_pick(self) -> Placement:
        with self._placement() as (flight, placement, save):
            operations.takeover_pick(flight)
            save()
            return placement

    def confirm_picked(self) -> Placement:
        with self._placement() as (flight, placement, save):
            result = operations.confirm_picked(flight)
            save()

            if result.has_job_modifications:
                with self.store.session() as session:
                    result.apply_job_modifications(session.job)
                    session.save_job()

            if result.continue_to_align:
                self.retry_align()

            return placement

    def abandon_pick(self) -> Placement:
        with self._placement() as (flight, placement, save):
            operations.abandon_pick(flight)
            save()

            self.machine.clear_pick(placement.part)

            return placement

    def disable_vacuum(self) -> Placement:
        return self._set_vacuum(enabled=False)

    def enable_vacuum(self) -> Placement:
        return self._set_vacuum(enabled=True)

    def _set_vacuum(self, *, enabled: bool):
        with self._placement() as (_, placement, _):
            placement.expect_takeover_pick()

            self.machine.set_vacuum_enabled(placement.part.nozzle, enabled=enabled)

            return placement

    def adjust_pick_position(self, position: Vec3) -> Placement:
        with self._placement() as (flight, placement, save):
            operations.adjust_pick_position(flight, position=position)
            save()

            self.machine.move_nozzle(placement.part.nozzle, position)

            return placement

    def move_to_initial_pick_position(self) -> Placement:
        with self._placement() as (_, placement, _):
            placement.expect_takeover_pick()

            fed_part = placement.fed_part
            assert fed_part is not None

            return self.adjust_pick_position(position=fed_part.pick_position)

    #
    # Aligning
    #

    def machine_align(self) -> Placement:
        with self._placement() as (flight, placement, save):
            target, options = operations.start_machine_aligning(flight)
            save()

            result = self.machine.align(
                target=target,
                detection_options=options,
            )

            result = self._save_align_result_image(result)

            operations.finish_machine_aligning(flight, result=result)
            save()

            return placement

    def _save_align_result_image(self, result: MachineAlignResult) -> MachineAlignResult:
        if not self.image_saver:
            return result

        match result:
            case Ok(aligned_part) if aligned_part.image is not None:
                image_ref = self.image_saver.save(aligned_part.image)
                return Ok(aligned_part.with_image_ref(image_ref))
            case Err(align_error) if align_error.image is not None:
                image_ref = self.image_saver.save(align_error.image)
                return Err(align_error.with_image_ref(image_ref))
            case _:
                return result

    def retry_align(self) -> Placement:
        return self.machine_align()

    def takeover_align(self) -> Placement:
        with self._placement() as (flight, placement, save):
            initial_pose = self.machine.get_part_pose(placement.target_part_pose)

            operations.takeover_align(flight, initial_pose)
            save()

            return placement

    def confirm_aligned(self):
        with self._placement() as (flight, placement, save):
            result = operations.confirm_aligned(flight)
            save()

            if result.has_job_modifications:
                with self.store.session() as session:
                    result.apply_job_modifications(session.job)
                    session.save_job()

            return placement

    def abandon_align(self):
        with self._placement() as (flight, placement, save):
            operations.abandon_align(flight)
            save()

            return placement

    def adjust_detection_options(self, options: DetectionOptions) -> Placement:
        with self._placement() as (flight, placement, save):
            operations.adjust_detection_options(flight, options=options)
            save()

            return placement

    def adjust_part_pose(self, offset: Vec2, rotation: Angle) -> Placement:
        with self._placement() as (flight, placement, save):
            placement.expect_takeover_align()

            aligned = self.machine.adjust_part_pose(
                target=placement.target_part_pose,
                offset=offset,
                rotation=rotation,
            )

            operations.adjust_part_pose(flight, aligned)
            save()

            return placement

    #
    # Placing
    #

    def place(self) -> Placement:
        with self._placement() as (flight, placement, save):
            source, destination = operations.start_placing(flight)

            save()

            self.machine.place(
                source,
                destination,
            )

            operations.finish_placing(flight)
            save()

            return placement

    #
    # Discarding
    #

    def discard(self, reason: FailedReason | None = None) -> Placement:
        with self._placement() as (flight, placement, save):
            part = operations.start_discarding(flight, reason=reason)
            save()

            self.machine.discard(
                part=part,
            )

            operations.finish_discarding(flight)
            save()

            return placement

    #
    # Cancellation
    #

    def cancel(self) -> Flight:
        """Cancel the entire flight, including any in-progress boards or placements."""
        with self.store.session() as session:
            flight = session.flight

            self.cancel_board()

            operations.cancel_flight(flight)
            session.save_flight()

            return flight

    def cancel_board(self) -> Board | None:
        """Cancels the current board, including any in-progress operations."""
        with self.store.session() as session:
            flight = session.flight
            board = flight.current_board

            if board is None:
                return None

            self.cancel_placement()

            operations.cancel_board(flight)
            session.save_flight()

            return board

    def cancel_placement(self) -> Placement | None:
        with self.store.session() as session:
            flight = session.flight
            placement = flight.current_placement

            if placement is None:
                return None

            if placement.is_discardable:
                placement = self.discard()

            operations.cancel_or_skip_placement(flight, placement)
            session.save_flight()

            return placement

    def skip_board(self, board_name: str) -> Board:
        """Skips a board that has not yet started."""
        with self.store.session() as session:
            flight = session.flight
            board = flight.boards[board_name]

            operations.skip_board(flight, board)
            session.save_flight()

            return board

    def skip_placement(
        self,
        board_name: str,
        placement_name: str,
    ) -> Placement:
        """Skips a placement that has not yet started."""
        with self.store.session() as session:
            flight = session.flight
            board = flight.boards[board_name]
            placement = board.placements[placement_name]

            operations.skip_placement(flight, placement)
            session.save_flight()

            return placement

    def reset_board(self, board_name: str) -> Board:
        """Resets a board and its placements, allowing them to be redone."""
        with self.store.session() as session:
            flight = session.flight
            board = flight.boards[board_name]

            operations.reset_board(flight, board)
            session.save_flight()

            return board

    def reset_placement(
        self,
        board_name: str,
        placement_name: str,
    ) -> Placement:
        """Resets a placement that has already been completed, allowing it to be redone."""
        with self.store.session() as session:
            flight = session.flight
            board = flight.boards[board_name]
            placement = board.placements[placement_name]

            operations.reset_placement(flight, placement)
            session.save_flight()

            return placement

    def _fail_placement(
        self,
        reason: FailedReason | None = None,
    ):
        with self._placement() as (flight, placement, save):
            if placement.is_discardable:
                self.discard(reason=reason)

            operations.fail_placement(flight, reason=reason or FailedReason.OPERATOR)
            save()
