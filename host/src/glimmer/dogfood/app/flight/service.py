# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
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
    AlignResult,
    Board,
    DetectionOptions,
    FailedReason,
    Flight,
    LastAction,
    LastActionType,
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
                self._feed_locked(session, placement)
                return
            case NextActionType.PICK:
                self._pick_locked(session, placement)
                return
            case NextActionType.ALIGN:
                self._align_locked(session, placement)
                return
            case NextActionType.PLACE:
                self._place_locked(session, placement)
                return
            case NextActionType.FAIL:
                self._fail_placement_locked(
                    session,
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
    def _placement_session(self) -> Generator[tuple[ISession, Placement]]:
        with self.store.session() as session:
            flight = session.flight
            placement = flight.expect_current_placement

            yield session, placement

    #
    # Feeding
    #

    def feed(self) -> Placement:
        with self._placement_session() as (session, placement):
            return self._feed_locked(session, placement)

    def _feed_locked(self, session: ISession, placement: Placement) -> Placement:
        part = placement.part

        feeder_name = self.machine.feeder_name_for_part(part)

        placement.start_feeding(feeder_name=feeder_name)
        session.save_flight()

        result = self.machine.feed(part=part)

        placement.finish_feeding(result=result)
        session.save_flight()

        return placement

    def retry_feed(self) -> Placement:
        with self._placement_session() as (session, placement):
            discard = placement.start_retry_feed()
            session.save_flight()

            if discard:
                self._discard_locked(session, placement)

            self._feed_locked(session, placement)

            session.save_flight()

            return placement

    def takeover_feed(self) -> Placement:
        with self._placement_session() as (session, placement):
            placement.takeover_feed()
            session.save_flight()
            return placement

    def confirm_fed(self) -> Placement:
        with self._placement_session() as (session, placement):
            retry_pick = placement.confirm_fed()
            session.save_flight()

            if retry_pick:
                self.retry_pick()

            return placement

    def abandon_feed(self) -> Placement:
        with self._placement_session() as (session, placement):
            placement.abandon_feed()
            session.save_flight()
            return placement

    #
    # Picking
    #

    def pick(self) -> Placement:
        with self._placement_session() as (session, placement):
            return self._pick_locked(session, placement)

    def _pick_locked(self, session: ISession, placement: Placement) -> Placement:
        part, _, pick_position = placement.start_picking()
        session.save_flight()

        result = self.machine.pick(
            part=part,
            pick_position=pick_position,
        )

        result = placement.finish_picking(result=result)
        session.save_flight()

        return placement

    def retry_pick(self) -> Placement:
        with self._placement_session() as (session, placement):
            discard = placement.start_retry_pick()
            session.save_flight()

            if discard:
                self._discard_locked(session, placement)

            return self._pick_locked(session, placement)

    def takeover_pick(self) -> Placement:
        with self._placement_session() as (session, placement):
            placement.takeover_pick()
            session.save_flight()
            return placement

    def confirm_picked(self) -> Placement:
        with self._placement_session() as (session, placement):
            retry_align = placement.confirm_picked()
            session.save_flight()

            self._maybe_save_pick_position(session, placement)

            if retry_align:
                self.retry_align()

            return placement

    def _maybe_save_pick_position(self, session: ISession, placement: Placement):
        adjusted_position = placement.adjusted_pick_position
        feeder_name = placement.feeder_name

        if feeder_name is None or adjusted_position is None:
            return

        feeder = session.job.feeders[feeder_name]
        feeder.pick_position = adjusted_position
        session.save_job()

    def abandon_pick(self) -> Placement:
        with self._placement_session() as (session, placement):
            placement.abandon_pick()
            session.save_flight()
            self.machine.clear_pick(placement.part)
            return placement

    def disable_vacuum(self) -> Placement:
        return self._set_vacuum(enabled=False)

    def enable_vacuum(self) -> Placement:
        return self._set_vacuum(enabled=True)

    def _set_vacuum(self, *, enabled: bool):
        with self._placement_session() as (_, placement):
            placement.expect_takeover_pick()
            self.machine.set_vacuum_enabled(placement.part.nozzle, enabled=enabled)
            return placement

    def adjust_pick_position(self, position: Vec3) -> Placement:
        with self._placement_session() as (session, placement):
            placement.adjust_pick_position(position=position)
            session.save_flight()

            self.machine.move_nozzle(placement.part.nozzle, position)

            return placement

    def move_to_initial_pick_position(self) -> Placement:
        with self._placement_session() as (_, placement):
            placement.expect_takeover_pick()

            fed_part = placement.fed_part
            assert fed_part is not None

            return self.adjust_pick_position(position=fed_part.pick_position)

    #
    # Aligning
    #

    def align(self) -> Placement:
        with self._placement_session() as (session, placement):
            return self._align_locked(session, placement)

    def _align_locked(self, session: ISession, placement: Placement) -> Placement:
        part, pose, detection_options = placement.start_aligning()
        session.save_flight()

        result = self.machine.visual_align(
            part=part,
            pose=pose,
            detection_options=detection_options,
        )

        result = self._save_align_result_image(result)

        _, modified_job = placement.finish_aligning(result=result)

        session.save_flight()

        if modified_job:
            session.save_job()

        return placement

    def _save_align_result_image(self, result: AlignResult) -> AlignResult:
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
        return self.align()

    def takeover_align(self) -> Placement:
        with self._placement_session() as (session, placement):
            initial = placement.aligned_part

            if initial is None:
                initial = self.machine.start_operator_align(part=placement.part)

            placement.takeover_align(initial)

            session.save_flight()
            return placement

    def confirm_aligned(self):
        with self._placement_session() as (session, placement):
            placement.confirm_aligned()
            session.save_flight()
            return placement

    def abandon_align(self):
        with self._placement_session() as (session, placement):
            placement.abandon_align()
            session.save_flight()

            return placement

    def adjust_detection_options(self, options: DetectionOptions) -> Placement:
        with self._placement_session() as (session, placement):
            placement.adjust_detection_options(options=options)
            session.save_flight()

            return placement

    def adjust_alignment(self, position: Vec2, rotation: Angle) -> Placement:
        with self._placement_session() as (session, placement):
            placement.expect_takeover_align()

            aligned = self.machine.move_part(
                part=placement.part,
                position=position,
                rotation=rotation,
            )

            placement.adjust_alignment(aligned)
            session.save_flight()

            return placement

    #
    # Placing
    #

    def place(self) -> Placement:
        with self._placement_session() as (session, placement):
            return self._place_locked(session, placement)

    def _place_locked(self, session: ISession, placement: Placement) -> Placement:
        part, aligned, pose = placement.start_placing()

        session.save_flight()

        self.machine.place(
            part=part,
            aligned=aligned,
            pose=pose,
        )
        placement.finish_placing()
        session.save_flight()

        return placement

    #
    # Discarding
    #

    def discard(self) -> Placement:
        with self._placement_session() as (session, placement):
            return self._discard_locked(session, placement)

    def _discard_locked(
        self,
        session: ISession,
        placement: Placement,
    ) -> Placement:
        part = placement.start_discarding()
        session.save_flight()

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
                self._discard_locked(
                    session,
                    placement,
                )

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

    def _fail_placement_locked(
        self,
        session: ISession,
        placement: Placement,
        reason: FailedReason | None = None,
    ):
        if placement.is_discardable:
            self._discard_locked(
                session,
                placement,
            )

        placement.fail(reason=reason or FailedReason.OPERATOR)
        session.save_flight()

    # TODO: Uncancel/reset?
