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
from .models import (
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
                # NOTE: Simple housekeeping methods like start/complete are called directly, since they aren't
                # expected to be available directly to users of the service.
                flight.start()
                return
            case NextActionType.FINISH_FLIGHT:
                flight.finish()
                return
            case NextActionType.NONE:
                flight.last_action = LastAction(type=LastActionType.FLIGHT_DONE)
                return
            case _:
                pass

        board = flight.expect_current_board

        match action.type:
            case NextActionType.START_BOARD:
                board.start()
                return
            case NextActionType.FINISH_BOARD:
                board.finish()
                return
            case NextActionType.NEXT_BOARD:
                # TODO: Should this be handled any differently?
                return
            case _:
                pass

        placement = flight.expect_current_placement

        match action.type:
            case NextActionType.START_PLACEMENT:
                placement.start()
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
                    placement,
                    reason=action.failed_reason,
                )
                return
            case NextActionType.FINISH_PLACEMENT:
                placement.finish()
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
    def _placement(self) -> Generator[tuple[Placement, Callable[[], None]]]:
        with self.store.session() as session:
            flight = session.flight
            placement = flight.expect_current_placement

            yield placement, session.save_flight

    #
    # Feeding
    #

    def feed(self) -> Placement:
        with self._placement() as (placement, save):
            part = placement.part

            feeder_name = self.machine.feeder_name_for_part(part)

            placement.start_feeding(feeder_name=feeder_name)
            save()

            result = self.machine.feed(part=part)

            placement.finish_feeding(result=result)
            save()

            return placement

    def retry_feed(self) -> Placement:
        with self._placement() as (placement, save):
            discard = placement.start_retry_feed()
            save()

            if discard:
                self.discard()

            return self.feed()

    def takeover_feed(self) -> Placement:
        with self._placement() as (placement, save):
            placement.takeover_feed()
            save()
            return placement

    def confirm_fed(self) -> Placement:
        with self._placement() as (placement, save):
            retry_pick = placement.confirm_fed()
            save()

            if retry_pick:
                self.retry_pick()

            return placement

    def abandon_feed(self) -> Placement:
        with self._placement() as (placement, save):
            placement.abandon_feed()
            save()
            return placement

    #
    # Picking
    #

    def pick(self) -> Placement:
        with self._placement() as (placement, save):
            info = placement.start_picking()
            save()

            result = self.machine.pick(
                part=info.part,
                pick_position=info.pick_position,
            )

            result = placement.finish_picking(result=result)
            save()

            return placement

    def retry_pick(self) -> Placement:
        with self._placement() as (placement, save):
            discard = placement.start_retry_pick()
            save()

            if discard:
                self.discard()

            return self.pick()

    def takeover_pick(self) -> Placement:
        with self._placement() as (placement, save):
            placement.takeover_pick()
            save()
            return placement

    def confirm_picked(self) -> Placement:
        with self._placement() as (placement, save):
            result = placement.confirm_picked()
            save()

            if result.has_job_modifications:
                with self.store.session() as session:
                    result.apply_job_modifications(session.job)
                    session.save_job()

            if result.continue_to_align:
                self.retry_align()

            return placement

    def abandon_pick(self) -> Placement:
        with self._placement() as (placement, save):
            placement.abandon_pick()
            save()
            self.machine.clear_pick(placement.part)
            return placement

    def disable_vacuum(self) -> Placement:
        return self._set_vacuum(enabled=False)

    def enable_vacuum(self) -> Placement:
        return self._set_vacuum(enabled=True)

    def _set_vacuum(self, *, enabled: bool):
        with self._placement() as (placement, _):
            placement.expect_takeover_pick()

            self.machine.set_vacuum_enabled(placement.part.nozzle, enabled=enabled)

            return placement

    def adjust_pick_position(self, position: Vec3) -> Placement:
        with self._placement() as (placement, save):
            placement.adjust_pick_position(position=position)
            save()

            self.machine.move_nozzle(placement.part.nozzle, position)

            return placement

    def move_to_initial_pick_position(self) -> Placement:
        with self._placement() as (placement, _):
            placement.expect_takeover_pick()

            fed_part = placement.fed_part
            assert fed_part is not None

            return self.adjust_pick_position(position=fed_part.pick_position)

    #
    # Aligning
    #

    def machine_align(self) -> Placement:
        with self.store.session() as session:
            placement = session.flight.expect_current_placement

            target, options = placement.start_machine_aligning()
            session.save_flight()

            result = self.machine.align(
                target=target,
                detection_options=options,
            )

            result = self._save_align_result_image(result)

            placement.finish_machine_aligning(result=result)

            session.save_flight()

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
        with self._placement() as (placement, save):
            initial_pose = self.machine.get_part_pose(placement.target_part_pose)

            placement.takeover_align(initial_pose)

            save()
            return placement

    def confirm_aligned(self):
        with self._placement() as (placement, save):
            result = placement.confirm_aligned()
            save()

            if result.has_job_modifications:
                with self.store.session() as session:
                    result.apply_job_modifications(session.job)
                    session.save_job()

            return placement

    def abandon_align(self):
        with self._placement() as (placement, save):
            placement.abandon_align()
            save()

            return placement

    def adjust_detection_options(self, options: DetectionOptions) -> Placement:
        with self._placement() as (placement, save):
            placement.adjust_detection_options(options=options)
            save()

            return placement

    def adjust_part_pose(self, offset: Vec2, rotation: Angle) -> Placement:
        with self._placement() as (placement, save):
            placement.expect_takeover_align()

            aligned = self.machine.adjust_part_pose(
                target=placement.target_part_pose,
                offset=offset,
                rotation=rotation,
            )

            placement.adjust_part_pose(aligned)
            save()

            return placement

    #
    # Placing
    #

    def place(self) -> Placement:
        with self._placement() as (placement, save):
            source, destination = placement.start_placing()

            save()

            self.machine.place(
                source,
                destination,
            )
            placement.finish_placing()
            save()

            return placement

    #
    # Discarding
    #

    def discard(self) -> Placement:
        with self._placement() as (placement, save):
            part = placement.start_discarding()
            save()

            self.machine.discard(
                part=part,
            )
            placement.finish_discarding()

            return placement

    #
    # Cancellation
    #

    def cancel(self) -> Flight:
        """Cancel the entire flight, including any in-progress boards or placements."""
        with self.store.session() as session:
            flight = session.flight

            self.cancel_board()

            flight.cancel()
            session.save_flight()

            return flight

    def cancel_board(self) -> Board | None:
        """Cancels the current board, including any in-progress placement."""
        with self.store.session() as session:
            flight = session.flight
            board = flight.current_board

            if board is None:
                return None

            self.cancel_placement()

            board.cancel()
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

            if placement.is_skippable:
                placement.skip()

            elif placement.is_cancellable:
                placement.cancel()

            session.save_flight()

            return placement

    def skip_board(self, board_name: str) -> Board:
        """Skips a board that has not yet started."""
        with self.store.session() as session:
            flight = session.flight
            board = flight.boards[board_name]
            board.skip()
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

            placement.skip()
            session.save_flight()

            return placement

    def reset_board(self, board_name: str) -> Board:
        """Resets a board and its placements, allowing them to be redone."""
        with self.store.session() as session:
            flight = session.flight
            board = flight.boards[board_name]

            board.reset()
            flight.handle_board_or_placement_reset()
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

            placement.reset()
            board.handle_placement_reset()
            flight.handle_board_or_placement_reset()
            session.save_flight()

            return placement

    def _fail_placement(
        self,
        placement: Placement,
        reason: FailedReason | None = None,
    ):
        with self.store.session() as session:
            if placement.is_discardable:
                self.discard()

            placement.fail(reason=reason or FailedReason.OPERATOR)
            session.save_flight()
