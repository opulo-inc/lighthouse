# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from .actions import Actions
from .flight import Flight
from .pause_points import PausePoints
from .repository import Repository
from .types.placement import (
    CancellablePlacement,
    DiscardablePlacement,
)


@dataclass(kw_only=True)
class BaseReview:
    flight: Flight

    @property
    def repository(self) -> Repository:
        return self.flight.repository

    @property
    def actions(self) -> Actions:
        return self.flight.actions

    @property
    def pause_points(self) -> PausePoints:
        return self.flight.runner.pause_points

    def resume(self):
        self.flight.runner.resume()

    def resume_and_pause_again(self):
        self.pause_again()
        self.resume()

    def pause_again(self):
        raise NotImplementedError

    def cancel_placement_(self, placement: DiscardablePlacement | CancellablePlacement):
        # TODO: This is blocking, since it may discard the part- should it just mark the placement as cancelling?
        self.actions.cancel_placement(placement)
        self.resume()

    def cancel_board(self):
        # TODO: This is blocking, since it may discard the part- should it just mark the placement as cancelling?
        # TODO: self.actions.cancel_board(self.board)
        self.resume()

    def cancel_job(self):
        # TODO: This is blocking, since it may discard the part- should it just mark the placement as cancelling?
        self.actions.cancel_all()
        self.resume()
