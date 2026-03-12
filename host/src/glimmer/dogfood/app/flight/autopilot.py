# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final, Literal, override

from glimmer.common import logging
from glimmer.common.events import Event
from glimmer.dogfood.common import lifespan

from .model import LastAction, LastActionType, PauseContext, PausedOn
from .service import Service
from .worker import State as AutopilotState
from .worker import Worker


@dataclass(kw_only=True, slots=True, repr=False)
class Autopilot(lifespan.SupportsLifespan):
    flight: Final[Service]

    on_state_changed: Final[Event[AutopilotState]] = field(default_factory=Event, init=False, repr=False)
    on_advanced: Final[Event[LastAction]] = field(default_factory=Event, init=False, repr=False)

    log: logging.Logger = field(init=False, repr=False, default_factory=lambda: logging.named("autopilot"))
    _worker: Worker = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._worker = Worker(
            loop=self._worker_loop,
        )
        # TODO: Consider having worker state changes update a `autopilot_state` field in the flight via the flight
        # service, so that changes are automatically propagated through the existing flight state management without
        # needing to separately listen to the autopilot's state changes.
        self._worker.on_state_changed.add_listener(self.on_state_changed.emit)

    @property
    def state(self) -> AutopilotState:
        return self._worker.state

    @property
    def paused_on(self) -> PausedOn | None:
        return self.flight.get().paused_on

    @override
    def lifespan(self):
        with lifespan.enter(self._worker):
            yield

    def pause(self, *, wait: Literal[False] | float = 30) -> None:
        self._worker.pause(wait=wait)

    def resume(self):
        self.flight.set_paused_on(None)
        self._worker.resume()

    def _worker_loop(self) -> None:
        self.log.debug("advancing...")

        flight = self.flight.advance()
        result = flight.last_action

        if result is None:
            self.log.warn("advance() returned None, assuming flight is done")
            self._worker.pause()
            return

        self.log.info(f"advanced: {result.description}")

        self.advance_result = result
        self.on_advanced.emit(result)

        if result.type == LastActionType.DONE:
            self.log.success("flight is done, pausing autopilot...")
            self._worker.pause()
            return

        if result.board is None or result.placement is None:
            return

        placement = flight.boards[result.board].placements[result.placement]
        context = PauseContext(
            last_action=result,
            placement=placement,
        )

        paused_on = flight.pause_points.match(context)

        if paused_on is None:
            return

        self.log.info("pause point hit, pausing autopilot...", pp=paused_on)

        self.flight.set_paused_on(paused_on)

        self._worker.pause()
