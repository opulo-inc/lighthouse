# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

from loglady import Logger

from glimmer.common import logging

from .actions import Actions
from .repository import Repository
from .types import Board, Placement
from .types.placement import (
    AlignedPlacement,
    AlignFailedPlacement,
    AligningPlacement,
    CancelledPlacement,
    DiscardedPlacement,
    DiscardingPlacement,
    FedPlacement,
    FeedFailedPlacement,
    FeedingPlacement,
    InitialPlacement,
    PickedPlacement,
    PickFailedPlacement,
    PickingPlacement,
    PlacedPlacement,
    PlacingPlacement,
)
from .types.placement_summary import get_placement_state_name


@dataclass(kw_only=True)
class Sequencer:
    repository: Repository = field(repr=False)
    actions: Actions = field(repr=False)

    log: Logger = field(
        default_factory=lambda: logging.bind(prefix="flight.sequencer"),
        init=False,
        repr=False,
        hash=False,
    )

    def step(self) -> Placement | None:
        # Fetch the current placement. If it's None, that means that job is complete.
        placement = self.repository.current_placement

        if placement is None:
            self.log.warn("no current placement, flight completed")
            return None

        self.log.info(
            "working on",
            board=placement.info.board_name,
            placement=placement.info.name,
            placement_state=get_placement_state_name(placement),
        )

        board = self.repository.get_board(placement.info.board_name)

        # Run the next action based on the state of the board and placement.
        match board.state:
            case Board.State.NOT_STARTED:
                self.actions.start_board(board)
            case Board.State.IN_PROGRESS:
                match placement:
                    case InitialPlacement():
                        self.actions.feed(placement)
                    case FeedingPlacement():
                        pass
                    case FeedFailedPlacement():
                        self.actions.cancel_placement(placement)
                    case FedPlacement():
                        self.actions.pick(placement)
                    case PickingPlacement():
                        pass
                    case PickFailedPlacement():
                        self.actions.cancel_placement(placement)
                    case PickedPlacement():
                        self.actions.align(placement)
                    case AligningPlacement():
                        pass
                    case AlignFailedPlacement():
                        self.actions.cancel_placement(placement)
                    case AlignedPlacement():
                        self.actions.place(placement)
                    case PlacingPlacement():
                        pass
                    case DiscardingPlacement():
                        pass
                    case DiscardedPlacement():
                        self.actions.cancel_placement(placement)
                    case PlacedPlacement() | CancelledPlacement():
                        pass
            case Board.State.COMPLETED | Board.State.CANCELLED:
                pass

        # Grab the updated placement to return
        placement = self.repository.get_placement(placement.info.board_name, placement.info.name)

        self.log.info(
            "step done with",
            board=placement.info.board_name,
            placement=placement.info.name,
            placement_state=get_placement_state_name(placement),
        )

        return placement
