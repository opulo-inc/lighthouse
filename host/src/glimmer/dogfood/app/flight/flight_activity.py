# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from typing import override

from glimmer.dogfood.framework import BaseActivity, action
from glimmer.dogfood.framework.result import Err, Ok

from .flight import Flight
from .pause_points import AnyPhase, PausablePhase
from .review_align import ReviewAlign
from .review_align_activity import ReviewAlignActivity
from .review_feed import ReviewFeed
from .review_feed_activity import ReviewFeedActivity
from .review_pick import ReviewPick
from .review_pick_activity import ReviewPickActivity
from .runner import Runner
from .types.board_summary import BoardSummary
from .types.placement import (
    AlignedPlacement,
    AlignFailedPlacement,
    FedPlacement,
    FeedFailedPlacement,
    PickedPlacement,
    PickFailedPlacement,
    is_cancellable,
)
from .types.placement_summary import get_placement_state_name


@dataclass(kw_only=True, frozen=True, slots=True)
class State:
    boards: Mapping[str, BoardSummary]
    current_board_name: str | None
    current_placement_name: str | None
    # TODO: Runner summary?
    state: Runner.State
    paused_reason: str | None
    failed_pause_point: bool
    placement_pause_points: dict[str, bool]
    part_pause_points: dict[str, bool]


@dataclass(kw_only=True)
class FlightActivity(BaseActivity):
    flight: Flight

    def __post_init__(self):
        self.flight.repository.add_listener(self.notify_listeners)
        self.flight.runner.add_listener(self._handle_runner_change)

    @property
    def runner(self) -> Runner:
        return self.flight.runner

    @property
    @override
    def state(self) -> State:
        repository = self.flight.repository
        runner = self.runner
        pause_points = runner.pause_points

        current_placement = repository.current_placement

        boards = {k: BoardSummary.create(b) for k, b in repository.boards.items()}

        # HACK: TODO: This is a temporary hack to avoid re-sending images to the client every time flight is updated. In
        # the future, we should have a slightly more sophisticated means of sending images that will allow us to avoid
        # this.
        for board in boards.values():
            for placement in board.placements.values():
                match placement.align_result:
                    case None:
                        continue
                    case Ok(value):
                        object.__setattr__(value, "image", None)
                    case Err(error):
                        object.__setattr__(error, "image", None)

        return State(
            boards=boards,
            current_board_name=current_placement.info.board_name if current_placement else None,
            current_placement_name=current_placement.info.name if current_placement else None,
            state=runner.state,
            paused_reason=runner.current_pause_point.reason if runner.current_pause_point else None,
            failed_pause_point=pause_points.failed_pause_point,
            placement_pause_points=dict.fromkeys(pause_points.placement_pause_points, True),
            part_pause_points=dict.fromkeys(pause_points.part_pause_points, True),
        )

    @override
    def on_stop(self) -> None:
        self.runner.stop()

    def _handle_runner_change(self):
        # NOTE: This can happen in a different thread, so we schedule the real method to be called soon on our thread.
        self.log.debug("scheduling handle_runner_change")
        self.context.call_soon(self.handle_runner_change)

    def handle_runner_change(self):
        self.notify_listeners()
        self.maybe_launch_review_activity()

    def maybe_launch_review_activity(self):
        log = self.log
        repository = self.flight.repository
        runner = self.runner

        if not self.context.is_current:
            log.debug("activity inactive, doing nothing")
            return

        if not runner.is_paused:
            log.debug("runner isn't paused, doing nothing")
            return

        if runner.is_step_pending:
            self.log.debug("running has a step still pending, doing nothing")
            return

        placement = repository.current_placement

        if placement is None:
            log.debug("runner paused but no current placement, doing nothing")
            return

        log = log.bind(
            placement=placement.info.name,
            state=get_placement_state_name(placement),
        )

        match placement:
            case FedPlacement() | FeedFailedPlacement():
                log.success("launching review feed activity")
                self.context.push_activity(
                    ReviewFeedActivity(
                        review=ReviewFeed(
                            flight=self.flight,
                            placement=placement,
                        )
                    )
                )
            case PickedPlacement() | PickFailedPlacement():
                log.success("launching review pick activity")
                self.context.push_activity(
                    ReviewPickActivity(
                        review=ReviewPick(
                            flight=self.flight,
                            placement=placement,
                        )
                    )
                )
            case AlignedPlacement() | AlignFailedPlacement():
                log.success("launching review align activity")
                self.context.push_activity(
                    ReviewAlignActivity(
                        review=ReviewAlign(
                            flight=self.flight,
                            placement=placement,
                        )
                    )
                )
            case _:
                log.debug("placement not in reviewable state, returning")
                return

    @action
    def pause(self) -> None:
        self.runner.pause(wait=True, timeout=20)

    @action
    def resume(self) -> None:
        self.runner.resume()

    @action
    def step_once(self) -> None:
        if self.runner.is_step_pending:
            return
        self.runner.step_once()

    @action
    def set_failed_pause_point(self, *, enabled: bool) -> None:
        self.runner.pause_points.set_failed_pause_point(enabled=enabled)

    @action
    def set_placement_pause_point(
        self,
        *,
        board_name: str,
        placement_name: str,
        phase: PausablePhase | AnyPhase,
        enabled: bool,
    ) -> None:
        self.runner.pause_points.set_placement_pause_point(
            board_name=board_name,
            placement_name=placement_name,
            phase=phase,
            enabled=enabled,
        )

    @action
    def set_part_pause_point(
        self,
        *,
        part_name: str,
        phase: PausablePhase | AnyPhase,
        enabled: bool,
    ) -> None:
        self.runner.pause_points.set_part_pause_point(
            part_name=part_name,
            phase=phase,
            enabled=enabled,
        )

    @action
    def cancel(self) -> None:
        self.runner.stop()
        self.flight.actions.cancel_all()

    @action
    def skip_board(self, *, board_name: str) -> None:
        actions = self.flight.actions
        repository = self.flight.repository

        with self._pause_runner():
            board = repository.get_board(board_name=board_name)
            actions.cancel_board(board)

    @action
    def skip_placement(self, *, board_name: str, placement_name: str) -> None:
        actions = self.flight.actions
        repository = self.flight.repository

        with self._pause_runner():
            placement = repository.get_placement(
                board_name=board_name,
                placement_name=placement_name,
            )

            if not is_cancellable(placement):
                msg = f"Placement {type(placement)} is not cancellable"
                raise ValueError(msg)

            actions.cancel_placement(placement=placement)

    @action
    def return_to_setup(self):
        self.context.pop_activity(value="setup")

    @action
    def return_to_preflight(self):
        self.context.pop_activity(value="preflight")

    @contextmanager
    def _pause_runner(self):
        runner = self.runner
        was_running = runner.is_running

        runner.pause(wait=True, timeout=20)

        yield

        # NOTE: if an exception occurs, we do not automatically resume the job.

        if was_running:
            runner.resume()
