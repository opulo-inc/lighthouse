# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry.angle import Angle
from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.result import Err, Ok
from glimmer.common.statemachine import InvalidStateError
from glimmer.dogfood.app.managed_images import ImageSaver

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
from .repository import ExclusiveContext, Repository


@dataclass(kw_only=True, slots=True)
class Service:
    flight: Final[Repository]
    machine: Final[IMachine]
    image_saver: Final[ImageSaver | None] = None

    def get(self) -> Flight:
        return self.flight.get()

    def peek(self) -> NextAction | None:
        flight = self.flight.get()
        return flight.next_action

    def advance(self) -> Flight:
        with self.flight.exclusive() as context:
            self._advance_locked(context)
            return context.flight

    def _advance_locked(self, context: ExclusiveContext):
        flight = context.flight
        action = flight.next_action

        match action.type:
            case NextActionType.INVALID:
                msg = f"Attempted advance() from invalid state, got: {action.description}"
                raise InvalidStateError(msg)
            case NextActionType.TRANSIENT:
                msg = f"Attempted advance during transient state, is it being concurrently modified? Got: {action.description}"
                raise InvalidStateError(msg)
            case NextActionType.START_FLIGHT:
                # NOTE: Simple housekeeping methods like start/complete are called directly, since they aren't
                # expected to be available directly to users of the service.
                flight.start()
                return
            case NextActionType.FINISH_FLIGHT:
                flight.finish()
                context.notify_done(flight.outcome)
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
                self._feed_locked(context, placement)
                return
            case NextActionType.PICK:
                self._pick_locked(context, placement)
                return
            case NextActionType.ALIGN:
                self._align_locked(context, placement)
                return
            case NextActionType.PLACE:
                self._place_locked(context, placement)
                return
            case NextActionType.FAIL:
                self._fail_placement_locked(
                    context,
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
            case _:
                pass

        msg = f"Unexpected action in advance(), got: {action.description}"
        raise InvalidStateError(msg)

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
        part, fed, pick_position = placement.start_picking()
        context.checkpoint()

        result = self.machine.pick(
            part=part,
            pick_position=pick_position,
        )

        result = placement.finish_picking(result=result)

        if result:  # noqa: SIM102
            # Save the adjusted pick position back to the feeder.
            # TODO: It probably makes sense to make this a method on `Job`/`JobRepository`?
            if (adjusted := placement.adjusted_pick_position) is not None:
                job = self.flight.job.get()
                feeder = job.feeders[fed.feeder_name]
                feeder.pick_position = adjusted
                self.flight.job.save()

        return placement

    def mark_pick_failed(self) -> Placement:
        with self.flight.exclusive() as context:
            placement = context.flight.expect_current_placement
            placement.mark_pick_failed()
            self.machine.clear_pick(placement.part)
            return placement

    def adjust_pick_position(self, position: Vec3) -> Placement:
        with self.flight.exclusive() as context:
            placement = context.flight.expect_current_placement
            placement.adjust_pick_position(position=position)
            self.machine.move_nozzle(placement.part.nozzle, position)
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

        result = self._save_align_result_image(result)

        succeeded = placement.finish_aligning(result=result)

        if succeeded:  # noqa: SIM102
            # Save the adjusted detection options back to the job.
            # TODO: It probably makes sense to make this a method on `Job`/`JobRepository`?
            if (adjusted := placement.adjusted_detection_options) is not None:
                job = self.flight.job.get()
                part = job.parts[part.name]
                part.light_sensitivity = adjusted.light_sensitivity
                part.size = Vec2(adjusted.diameter, adjusted.diameter)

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

    def adjust_detection_options(self, options: DetectionOptions) -> Placement:
        with self.flight.exclusive() as context:
            placement = context.flight.expect_current_placement
            placement.adjust_detection_options(options=options)
            return placement

    def adjust_alignment(self, position: Vec2, rotation: Angle) -> Placement:
        with self.flight.exclusive() as context:
            placement = context.flight.expect_current_placement

            if placement.state != placement.state.ALIGN_REVIEW:
                initial = self.machine.start_operator_align(part=placement.part)
                placement.review_align(initial)
                context.checkpoint()

            aligned = self.machine.move_part(
                part=placement.part,
                position=position,
                rotation=rotation,
            )
            placement.adjust_alignment(aligned)
            return placement

    def confirm_aligned(self):
        with self.flight.exclusive() as context:
            placement = context.flight.expect_current_placement
            placement.confirm_aligned()
            return placement

    def place(self) -> Placement:
        with self.flight.exclusive() as context:
            placement = context.flight.expect_current_placement
            return self._place_locked(context, placement)

    def _place_locked(self, context: ExclusiveContext, placement: Placement) -> Placement:
        part, aligned, pose = placement.start_placing()
        context.checkpoint()

        self.machine.place(
            part=part,
            aligned=aligned,
            pose=pose,
        )
        placement.finish_placing()

        return placement

    def discard(self) -> Placement:
        with self.flight.exclusive() as context:
            placement = context.flight.expect_current_placement
            return self._discard_locked(context, placement)

    def _discard_locked(
        self,
        context: ExclusiveContext,
        placement: Placement,
    ) -> Placement:
        part = placement.start_discarding()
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
                self._cancel_current_placement_locked(context)

            if flight.cancel():
                context.notify_done(flight.outcome)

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
            self._cancel_current_placement_locked(context)

        board.cancel()

        return board

    def cancel_placement(
        self,
        board_name: str,
        placement_name: str,
        *,
        discard_if_needed: bool = True,
    ) -> Placement:
        with self.flight.exclusive() as context:
            flight = context.flight
            board = flight.boards[board_name]
            placement = board.placements[placement_name]

            return self._cancel_placement_locked(
                context,
                placement,
                discard_if_needed=discard_if_needed,
            )

    def cancel_current_placement(self) -> Placement | None:
        with self.flight.exclusive() as context:
            return self._cancel_current_placement_locked(context)

    def _cancel_current_placement_locked(self, context: ExclusiveContext) -> Placement | None:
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
        *,
        discard_if_needed: bool = True,
    ) -> Placement:
        if discard_if_needed and placement.is_discardable:
            self._discard_locked(
                context,
                placement,
            )

        placement.cancel()

        return placement

    def _fail_placement_locked(
        self,
        context: ExclusiveContext,
        placement: Placement,
        reason: FailedReason | None = None,
    ):
        if placement.is_discardable:
            self._discard_locked(
                context,
                placement,
            )

        placement.fail(reason=reason or FailedReason.OPERATOR)

    # TODO: Uncancel/reset?
