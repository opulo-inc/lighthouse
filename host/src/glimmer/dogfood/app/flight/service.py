# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import threading
from collections.abc import Callable, Generator
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Emitter
from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.common.result import Err, Ok
from glimmer.common.statemachine import InvalidStateError
from glimmer.dogfood.app import feeders, job, managed_images
from glimmer.dogfood.common import store as storepkg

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

type IStore = storepkg.singleton.IStore[Flight]


class IReadOnlyService(Protocol):
    def get(self) -> Flight: ...

    on_changed: Final[Emitter[Flight]]


@dataclass(kw_only=True, slots=True)
class Service:
    job: Final[job.Service]
    feeders: Final[feeders.Service]
    images: Final[managed_images.IWriter]
    machine: Final[IMachine]
    store: Final[IStore] = field(
        repr=False, default_factory=lambda: storepkg.singleton.MemoryStore[Flight](Flight.create_empty())
    )

    on_changed: Final[Emitter[Flight]] = field(default_factory=Emitter, repr=False)

    # NOTE: Flight uses an explicit lock since autopilot will concurrently modify its state.
    _lock: threading.RLock = field(init=False, repr=False, default_factory=threading.RLock)

    def __post_init__(self):
        self.store.save(Flight(job=self.job.get()))

    @contextmanager
    def lock(self):
        with self._lock:
            yield self

    @contextmanager
    def _mut(self) -> Generator[tuple[Flight, Callable[[], None]]]:
        with self.lock():
            flight = self.store.get()

            def notify():
                self.store.save(flight)
                self.on_changed.emit(flight)

            yield flight, notify

            notify()

    def setup(self):
        with self.lock():
            job = self.job.get()
            flight = Flight(job=job)
            self.store.save(flight)
            self.on_changed.emit(flight)

    def get(self) -> Flight:
        return self.store.get()

    def peek(self) -> NextAction | None:
        with suppress(storepkg.DoesNotExistError):
            return self.get().next_action
        return None

    #
    # Pause points
    #

    def add_pause_point(self, pause_point: PausePoint):
        with self._mut() as (flight, _):
            flight.pause_points.add(pause_point)

    def remove_pause_point(self, pause_point: PausePoint):
        with self._mut() as (flight, _):
            flight.pause_points.remove(pause_point)

    def set_pause_on_fail(self, *, enabled: bool):
        with self._mut() as (flight, _):
            flight.pause_points.pause_on_fail = enabled

    def set_paused_on(self, paused_on: PausedOn | None):
        with self._mut() as (flight, _):
            flight.paused_on = paused_on

    #
    # Advance
    #

    def advance(self) -> Flight:
        with self._mut() as (flight, _):
            self._advance_locked(flight)
        return flight

    def _advance_locked(self, flight: Flight):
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
    # Placements
    #

    @contextmanager
    def _placement_mut(self) -> Generator[_PlacementMut]:
        with self._mut() as (flight, _):
            yield _PlacementMut(
                svc=self,
                placement=flight.expect_current_placement,
            )

    #
    # Feeding
    #

    def feed(self) -> Placement:
        with self._placement_mut() as s:
            part = operations.start_feeding(s.flight)

            feeder = self.feeders.feeder_for_part(part.name)
            feeder_name = operations.resolve_feeder(s.flight, feeder)
            s.save()

            match feeder_name:
                case Err() as err:
                    result = err
                case Ok(feeder_name):
                    result = self.feeders.feed(feeder_name)

            operations.finish_feeding(s.flight, result)

            return s.placement

    def retry_feed(self) -> Placement:
        with self._placement_mut() as s:
            must_discard = operations.start_retry_feed(s.flight)

            s.save()

            if must_discard:
                self.discard()

            return self.feed()

    def takeover_feed(self) -> Placement:
        with self._placement_mut() as s:
            operations.takeover_feed(s.flight)
            return s.placement

    def confirm_fed(self) -> Placement:
        with self._placement_mut() as s:
            retry_pick = operations.confirm_fed(s.flight)
            s.save()

            if retry_pick:
                self.retry_pick()

            return s.placement

    def abandon_feed(self) -> Placement:
        with self._placement_mut() as s:
            operations.abandon_feed(s.flight)
            return s.placement

    #
    # Picking
    #

    def pick(self) -> Placement:
        with self._placement_mut() as s:
            info = operations.start_picking(s.flight)
            s.save()

            result = self.machine.pick(info)

            operations.finish_picking(s.flight, result)

            return s.placement

    def retry_pick(self) -> Placement:
        with self._placement_mut() as s:
            must_discard = operations.start_retry_pick(s.flight)
            s.save()

            if must_discard:
                self.discard()

            return self.pick()

    def takeover_pick(self) -> Placement:
        with self._placement_mut() as s:
            operations.takeover_pick(s.flight)
            return s.placement

    def confirm_picked(self) -> Placement:
        with self._placement_mut() as s:
            result = operations.confirm_picked(s.flight)
            s.save()

            if result.updated_pick_position is not None:
                self.feeders.correct_last_pick_position(result.feeder_name, result.updated_pick_position)

            if result.continue_to_align:
                self.retry_align()

            return s.placement

    def abandon_pick(self) -> Placement:
        with self._placement_mut() as s:
            operations.abandon_pick(s.flight)
            s.save()

            self.machine.clear_pick(s.placement.part)

            return s.placement

    def discard(self) -> Placement:
        with self._placement_mut() as s:
            part = operations.start_discarding(s.flight)
            s.save()

            self.machine.discard(part=part)

            operations.finish_discarding(s.flight)

            return s.placement

    def disable_vacuum(self) -> Placement:
        return self._set_vacuum(enabled=False)

    def enable_vacuum(self) -> Placement:
        return self._set_vacuum(enabled=True)

    def _set_vacuum(self, *, enabled: bool):
        with self._placement_mut() as s:
            s.placement.expect_takeover_pick()

            self.machine.set_vacuum_enabled(s.placement.part.nozzle, enabled=enabled)

            return s.placement

    def adjust_pick_position(self, position: Vec3) -> Placement:
        with self._placement_mut() as s:
            operations.adjust_pick_position(s.flight, position=position)
            s.save()

            self.machine.move_nozzle(s.placement.part.nozzle, position)

            return s.placement

    def move_to_initial_pick_position(self) -> Placement:
        with self._placement_mut() as s:
            s.placement.expect_takeover_pick()

            fed_part = s.placement.feed_info
            assert fed_part is not None

            return self.adjust_pick_position(position=fed_part.pick_position)

    #
    # Aligning
    #

    def machine_align(self) -> Placement:
        with self._placement_mut() as s:
            target, options = operations.start_machine_aligning(s.flight)
            s.save()

            result = self.machine.align(
                target=target,
                detection_options=options,
            )

            result = self._save_align_result_image(self.images, result)

            operations.finish_machine_aligning(s.flight, result=result)

            return s.placement

    def _save_image(
        self, writer: managed_images.IWriter, image: managed_images.ImageOrRef | None
    ) -> managed_images.ImageRef | None:
        if image is None:
            return None
        return writer.save(image)

    def _save_align_result_image(
        self, writer: managed_images.IWriter, result: MachineAlignResult
    ) -> MachineAlignResult:
        match result:
            case Ok(aligned_part):
                return Ok(
                    aligned_part.with_image_refs(
                        self._save_image(writer, aligned_part.original_image),
                        self._save_image(writer, aligned_part.annotated_image),
                    )
                )
            case Err(align_error):
                return Err(
                    align_error.with_image_refs(
                        self._save_image(writer, align_error.original_image),
                        self._save_image(writer, align_error.annotated_image),
                    )
                )
            case _:
                return result

    def retry_align(self) -> Placement:
        return self.machine_align()

    def takeover_align(self) -> Placement:
        with self._placement_mut() as s:
            initial_pose = self.machine.get_part_pose(
                s.placement.expect_target_part_pose(),
            )

            operations.takeover_align(s.flight, initial_pose)

            return s.placement

    def confirm_aligned(self):
        with self._placement_mut() as s:
            result = operations.confirm_aligned(s.flight)
            s.save()

            if operations.apply_confirm_aligned_job_updates(result, s.job):
                s.save_job()

            return s.placement

    def abandon_align(self):
        with self._placement_mut() as s:
            operations.abandon_align(s.flight)
            return s.placement

    def adjust_detection_options(self, options: DetectionOptions) -> Placement:
        with self._placement_mut() as s:
            operations.adjust_detection_options(s.flight, options=options)
            return s.placement

    def adjust_part_pose(self, offset: Vec2, rotation: Angle) -> Placement:
        with self._placement_mut() as s:
            s.placement.expect_takeover_align()

            aligned = self.machine.adjust_part_pose(
                target=s.placement.expect_target_part_pose(),
                offset=offset,
                rotation=rotation,
            )

            operations.adjust_part_pose(s.flight, aligned)

            return s.placement

    #
    # Placing
    #

    def place(self) -> Placement:
        with self._placement_mut() as s:
            source, destination = operations.start_placing(s.flight)

            s.save()

            self.machine.place(
                source,
                destination,
            )

            operations.finish_placing(s.flight)

            return s.placement

    #
    # Cancellation
    #

    def cancel(self) -> Flight:
        """Cancel the entire flight, including any in-progress boards or placements."""
        with self._mut() as (flight, notify):
            self.cancel_board()

            operations.cancel_flight(flight)

            notify()

            self.machine.park()

            return flight

    def cancel_board(self) -> Board | None:
        """Cancels the current board, including any in-progress operations."""
        with self._mut() as (flight, _):
            board = flight.current_board

            if board is None:
                return None

            self.cancel_placement()

            operations.cancel_board(flight)

            return board

    def cancel_placement(self) -> Placement | None:
        with self._mut() as (flight, _):
            placement = flight.current_placement

            if placement is None:
                return None

            if placement.is_discardable:
                placement = self.discard()

            operations.cancel_or_skip_placement(flight, placement)

            return placement

    def skip_board(self, board_name: str) -> Board:
        """Skips a board that has not yet started."""
        with self._mut() as (flight, _):
            board = flight.boards[board_name]

            operations.skip_board(flight, board)

            return board

    def skip_placement(
        self,
        board_name: str,
        placement_name: str,
    ) -> Placement:
        """Skips a placement that has not yet started."""
        with self._mut() as (flight, _):
            board = flight.boards[board_name]
            placement = board.placements[placement_name]

            operations.skip_placement(flight, placement)

            return placement

    def reset_board(self, board_name: str) -> Board:
        """Resets a board and its placements, allowing them to be redone."""
        with self._mut() as (flight, _):
            board = flight.boards[board_name]

            operations.reset_board(flight, board)

            return board

    def reset_placement(
        self,
        board_name: str,
        placement_name: str,
    ) -> Placement:
        """Resets a placement that has already been completed, allowing it to be redone."""
        with self._mut() as (flight, _):
            board = flight.boards[board_name]
            placement = board.placements[placement_name]

            operations.reset_placement(flight, placement)

            return placement

    def _fail_placement(self, reason: FailedReason | None):
        with self._placement_mut() as s:
            if s.placement.is_discardable:
                self.discard()

            operations.fail_placement(s.flight, reason=reason)
            s.save()


@dataclass(kw_only=True, slots=True, frozen=True)
class _PlacementMut:
    svc: Service
    placement: Placement

    @property
    def flight(self) -> Flight:
        return self.svc.store.get()

    @property
    def job(self) -> job.Job:
        return self.svc.job.get()

    def save(self):
        flight = self.flight
        self.svc.store.save(flight)
        self.svc.on_changed.emit(flight)

    def save_job(self):
        self.svc.job.update(self.job)
