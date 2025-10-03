# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import override

from glimmer.dogfood.framework import BaseActivity, action

from .flight import Flight
from .review_align import ReviewAlign
from .review_align_activity import ReviewAlignActivity
from .review_feed import ReviewFeed
from .review_feed_activity import ReviewFeedActivity
from .review_pick import ReviewPick
from .review_pick_activity import ReviewPickActivity
from .sequencer import PlacementPhase, Sequencer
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


@dataclass(kw_only=True, frozen=True, slots=True)
class State:
    boards: Mapping[str, BoardSummary]
    current_board_name: str | None
    current_placement_name: str | None
    sequencer_state: Sequencer.State
    pause_after_failure: bool
    placement_pause_points: dict[str, bool]
    part_pause_points: dict[str, bool]


@dataclass(kw_only=True)
class FlightActivity(BaseActivity):
    flight: Flight

    def __post_init__(self):
        self.flight.repository.add_listener(self.notify_listeners)

    @property
    @override
    def state(self) -> State:
        repository = self.flight.repository
        sequencer = self.flight.sequencer

        current_placement = repository.current_placement

        return State(
            boards={k: BoardSummary.create(b) for k, b in repository.boards.items()},
            current_board_name=current_placement.info.board_name if current_placement else None,
            current_placement_name=current_placement.info.name if current_placement else None,
            sequencer_state=sequencer.state,
            pause_after_failure=sequencer.pause_after_failure,
            placement_pause_points={",".join(p or "*" for p in k): True for k in sequencer.placement_pause_points},
            part_pause_points={",".join(p or "*" for p in k): True for k in sequencer.part_pause_points},
        )

    def maybe_launch_review_activity(self):
        if not self.flight.sequencer.paused:
            return

        placement = self.flight.repository.current_placement

        if placement is None:
            return

        match placement:
            case FedPlacement() | FeedFailedPlacement():
                self.navigator.push(
                    lambda: ReviewFeedActivity(
                        review=ReviewFeed(
                            sequencer=self.flight.sequencer,
                            placement=placement,
                        )
                    )
                )
            case PickedPlacement() | PickFailedPlacement():
                self.navigator.push(
                    lambda: ReviewPickActivity(
                        review=ReviewPick(
                            sequencer=self.flight.sequencer,
                            placement=placement,
                        )
                    )
                )
            case AlignedPlacement() | AlignFailedPlacement():
                self.navigator.push(
                    lambda: ReviewAlignActivity(
                        review=ReviewAlign(
                            sequencer=self.flight.sequencer,
                            placement=placement,
                        )
                    )
                )
            case _:
                return

    @action
    def pause(self) -> None:
        self.flight.sequencer.pause_after_next = True

    @action
    def resume(self) -> None:
        # TODO: Eventually this should let the sequencer run autonomously.
        self.flight.sequencer.resume()
        return self.step()

    @action
    def step(self) -> None:
        self.flight.sequencer.step_once()
        self.maybe_launch_review_activity()

    @action
    def set_pause_after_failure(self, *, enabled: bool) -> None:
        self.flight.sequencer.pause_after_failure = enabled

    @action
    def set_placement_pause_point(
        self, *, board_name: str, placement_name: str, phase: PlacementPhase, enabled: bool
    ) -> None:
        self.flight.sequencer.set_placement_pause_point(
            board_name=board_name, placement_name=placement_name, phase=phase, enabled=enabled
        )

    @action
    def set_part_pause_point(self, *, part_name: str, phase: PlacementPhase, enabled: bool) -> None:
        self.flight.sequencer.set_part_pause_point(part_name=part_name, phase=phase, enabled=enabled)

    @action
    def cancel(self) -> None:
        # TODO: When the sequencer is capable of running automatically, this will need to pause it!
        self.flight.actions.cancel_all()

    @action
    def skip_board(self, *, board_name: str) -> None:
        # TODO: When the sequencer is capable of running automatically, this will need to pause it!
        board = self.flight.repository.get_board(board_name=board_name)
        self.flight.actions.cancel_board(board)

    @action
    def skip_placement(self, *, board_name: str, placement_name: str) -> None:
        # TODO: When the sequencer is capable of running automatically, this will need to pause it!
        placement = self.flight.repository.get_placement(board_name=board_name, placement_name=placement_name)

        if not is_cancellable(placement):
            msg = f"Placement {type(placement)} is not cancellable"
            raise ValueError(msg)

        self.flight.actions.cancel_placement(placement=placement)
