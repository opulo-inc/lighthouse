# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.common.result import Err, Ok
from glimmer.common.statemachine import InvalidStateError
from glimmer.dogfood.app import managed_images
from glimmer.dogfood.app.job import Job
from glimmer.dogfood.common.datastore import DoesNotExistError, IDatastore, IWriter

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
    PausedOn,
    PausePoint,
    Placement,
    operations,
)


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[IDatastore]
    image_writer: Final[managed_images.IWriter]
    machine: Final[IMachine]

    @contextmanager
    def _writer(self) -> Generator[tuple[IWriter, Flight]]:
        with self.store.writer() as writer:
            flight = writer.get(Flight)
            yield writer, flight

    @contextmanager
    def _placement_writer(self) -> Generator[_PlacementSession]:
        with self._writer() as (writer, flight):
            placement = flight.expect_current_placement

            yield _PlacementSession(
                writer=writer,
                placement=placement,
            )

    def get(self) -> Flight:
        with self.store.reader() as s:
            return s.get(Flight)

    def peek(self) -> NextAction | None:
        with suppress(DoesNotExistError):
            return self.get().next_action
        return None

    #
    # Pause points
    #

    def add_pause_point(self, pause_point: PausePoint):
        with self._writer() as (s, flight):
            flight.pause_points.add(pause_point)
            s.save(flight)

    def remove_pause_point(self, pause_point: PausePoint):
        with self._writer() as (s, flight):
            flight.pause_points.remove(pause_point)
            s.save(flight)

    def set_pause_on_fail(self, *, enabled: bool):
        with self._writer() as (s, flight):
            flight.pause_points.pause_on_fail = enabled
            s.save(flight)

    def set_paused_on(self, paused_on: PausedOn | None):
        with self._writer() as (s, flight):
            flight.paused_on = paused_on
            s.save(flight)

    #
    # Advance
    #

    def advance(self) -> Flight:
        with self._writer() as (s, flight):
            self._advance_locked(s, flight)
            return s.save(flight)

    def _advance_locked(self, writer: IWriter, flight: Flight):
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
                self.machine.park()
                operations.finish_flight(flight)
                return
            case NextActionType.NONE:
                flight.last_action = LastAction(type=LastActionType.DONE)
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
                self._fail_placement(reason=action.failed_reason)
                return
            case NextActionType.FINISH_PLACEMENT:
                operations.finish_placement(flight)
                return
            case NextActionType.TAKEOVER:
                msg = "Can not advance while awaiting operator action"
                raise InvalidStateError(msg)

        msg = f"Unexpected action in advance, got: {action.description}"
        raise InvalidStateError(msg)

    #
    # Feeding
    #

    def feed(self) -> Placement:
        with self._placement_writer() as s:
            start_result = operations.start_feeding(s.flight)
            s.save()

            match start_result:
                case Err() as feed_result:
                    pass
                case Ok(feeder):
                    feed_result = self.machine.feed(feeder)

            operations.finish_feeding(s.flight, feed_result)
            s.save()

            return s.placement

    def retry_feed(self) -> Placement:
        with self._placement_writer() as s:
            must_discard = operations.start_retry_feed(s.flight)

            s.save()

            if must_discard:
                self.discard()

            return self.feed()

    def takeover_feed(self) -> Placement:
        with self._placement_writer() as s:
            operations.takeover_feed(s.flight)
            s.save()
            return s.placement

    def confirm_fed(self) -> Placement:
        with self._placement_writer() as s:
            retry_pick = operations.confirm_fed(s.flight)
            s.save()

            if retry_pick:
                self.retry_pick()

            return s.placement

    def abandon_feed(self) -> Placement:
        with self._placement_writer() as s:
            operations.abandon_feed(s.flight)
            s.save()
            return s.placement

    #
    # Picking
    #

    def pick(self) -> Placement:
        with self._placement_writer() as s:
            info = operations.start_picking(s.flight)
            s.save()

            result = self.machine.pick(info)

            operations.finish_picking(s.flight, result)
            s.save()

            return s.placement

    def retry_pick(self) -> Placement:
        with self._placement_writer() as s:
            must_discard = operations.start_retry_pick(s.flight)
            s.save()

            if must_discard:
                self.discard()

            return self.pick()

    def takeover_pick(self) -> Placement:
        with self._placement_writer() as s:
            operations.takeover_pick(s.flight)
            s.save()
            return s.placement

    def confirm_picked(self) -> Placement:
        with self._placement_writer() as s:
            result = operations.confirm_picked(s.flight)
            s.save()

            if operations.apply_confirm_picked_job_updates(result, s.job):
                s.save_job()

            if result.continue_to_align:
                self.retry_align()

            return s.placement

    def abandon_pick(self) -> Placement:
        with self._placement_writer() as s:
            operations.abandon_pick(s.flight)
            s.save()

            self.machine.clear_pick(s.placement.part)

            return s.placement

    def discard(self) -> Placement:
        with self._placement_writer() as s:
            part = operations.start_discarding(s.flight)
            s.save()

            self.machine.discard(part=part)

            operations.finish_discarding(s.flight)
            s.save()

            return s.placement

    def disable_vacuum(self) -> Placement:
        return self._set_vacuum(enabled=False)

    def enable_vacuum(self) -> Placement:
        return self._set_vacuum(enabled=True)

    def _set_vacuum(self, *, enabled: bool):
        with self._placement_writer() as s:
            s.placement.expect_takeover_pick()

            self.machine.set_vacuum_enabled(s.placement.part.nozzle, enabled=enabled)

            return s.placement

    def adjust_pick_position(self, position: Vec3) -> Placement:
        with self._placement_writer() as s:
            operations.adjust_pick_position(s.flight, position=position)
            s.save()

            self.machine.move_nozzle(s.placement.part.nozzle, position)

            return s.placement

    def move_to_initial_pick_position(self) -> Placement:
        with self._placement_writer() as s:
            s.placement.expect_takeover_pick()

            fed_part = s.placement.feed_info
            assert fed_part is not None

            return self.adjust_pick_position(position=fed_part.pick_position)

    #
    # Aligning
    #

    def machine_align(self) -> Placement:
        with self._placement_writer() as s:
            target, options = operations.start_machine_aligning(s.flight)
            s.save()

            result = self.machine.align(
                target=target,
                detection_options=options,
            )

            result = self._save_align_result_image(result)

            operations.finish_machine_aligning(s.flight, result=result)
            s.save()

            return s.placement

    def _save_image(self, image: managed_images.ImageOrRef | None) -> managed_images.ImageRef | None:
        if image is None:
            return None
        return self.image_writer.save(image)

    def _save_align_result_image(self, result: MachineAlignResult) -> MachineAlignResult:
        match result:
            case Ok(aligned_part):
                return Ok(
                    aligned_part.with_image_refs(
                        self._save_image(aligned_part.original_image),
                        self._save_image(aligned_part.annotated_image),
                    )
                )
            case Err(align_error):
                return Err(
                    align_error.with_image_refs(
                        self._save_image(align_error.original_image),
                        self._save_image(align_error.annotated_image),
                    )
                )
            case _:
                return result

    def retry_align(self) -> Placement:
        return self.machine_align()

    def takeover_align(self) -> Placement:
        with self._placement_writer() as s:
            initial_pose = self.machine.get_part_pose(
                s.placement.expect_target_part_pose(),
            )

            operations.takeover_align(s.flight, initial_pose)
            s.save()

            return s.placement

    def confirm_aligned(self):
        with self._placement_writer() as s:
            result = operations.confirm_aligned(s.flight)
            s.save()

            if operations.apply_confirm_aligned_job_updates(result, s.job):
                s.save_job()

            return s.placement

    def abandon_align(self):
        with self._placement_writer() as s:
            operations.abandon_align(s.flight)
            s.save()

            return s.placement

    def adjust_detection_options(self, options: DetectionOptions) -> Placement:
        with self._placement_writer() as s:
            operations.adjust_detection_options(s.flight, options=options)
            s.save()

            return s.placement

    def adjust_part_pose(self, offset: Vec2, rotation: Angle) -> Placement:
        with self._placement_writer() as s:
            s.placement.expect_takeover_align()

            aligned = self.machine.adjust_part_pose(
                target=s.placement.expect_target_part_pose(),
                offset=offset,
                rotation=rotation,
            )

            operations.adjust_part_pose(s.flight, aligned)
            s.save()

            return s.placement

    #
    # Placing
    #

    def place(self) -> Placement:
        with self._placement_writer() as s:
            source, destination = operations.start_placing(s.flight)

            s.save()

            self.machine.place(
                source,
                destination,
            )

            operations.finish_placing(s.flight)
            s.save()

            return s.placement

    #
    # Cancellation
    #

    def cancel(self) -> Flight:
        """Cancel the entire flight, including any in-progress boards or placements."""
        with self._writer() as (s, flight):
            self.cancel_board()

            operations.cancel_flight(flight)
            s.save(flight)

            self.machine.park()

            return flight

    def cancel_board(self) -> Board | None:
        """Cancels the current board, including any in-progress operations."""
        with self._writer() as (s, flight):
            board = flight.current_board

            if board is None:
                return None

            self.cancel_placement()

            operations.cancel_board(flight)
            s.save(flight)

            return board

    def cancel_placement(self) -> Placement | None:
        with self._writer() as (s, flight):
            placement = flight.current_placement

            if placement is None:
                return None

            if placement.is_discardable:
                placement = self.discard()

            operations.cancel_or_skip_placement(flight, placement)
            s.save(flight)

            return placement

    def skip_board(self, board_name: str) -> Board:
        """Skips a board that has not yet started."""
        with self._writer() as (s, flight):
            board = flight.boards[board_name]

            operations.skip_board(flight, board)
            s.save(flight)

            return board

    def skip_placement(
        self,
        board_name: str,
        placement_name: str,
    ) -> Placement:
        """Skips a placement that has not yet started."""
        with self._writer() as (s, flight):
            board = flight.boards[board_name]
            placement = board.placements[placement_name]

            operations.skip_placement(flight, placement)
            s.save(flight)

            return placement

    def reset_board(self, board_name: str) -> Board:
        """Resets a board and its placements, allowing them to be redone."""
        with self._writer() as (s, flight):
            board = flight.boards[board_name]

            operations.reset_board(flight, board)
            s.save(flight)

            return board

    def reset_placement(
        self,
        board_name: str,
        placement_name: str,
    ) -> Placement:
        """Resets a placement that has already been completed, allowing it to be redone."""
        with self._writer() as (s, flight):
            board = flight.boards[board_name]
            placement = board.placements[placement_name]

            operations.reset_placement(flight, placement)
            s.save(flight)

            return placement

    def _fail_placement(self, reason: FailedReason | None):
        with self._placement_writer() as s:
            if s.placement.is_discardable:
                self.discard()

            operations.fail_placement(s.flight, reason=reason)
            s.save()


@dataclass(kw_only=True, slots=True, frozen=True)
class _PlacementSession:
    writer: IWriter
    placement: Placement

    @property
    def flight(self) -> Flight:
        return self.writer.get(Flight)

    @property
    def job(self) -> Job:
        return self.writer.get(Job)

    def save(self):
        self.writer.save(self.flight)

    def save_job(self):
        self.writer.save(self.job)
