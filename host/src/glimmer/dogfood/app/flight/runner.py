# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Final, Literal, override

from glimmer.common import logging
from glimmer.common.events import Emitter
from glimmer.dogfood.common import lifespan

from .models import LastAction, LastActionType, PauseContext, PausedOn, PausePoints
from .service import Service
from .worker import State, Worker


@dataclass(kw_only=True, slots=True, repr=False)
class Runner(lifespan.SupportsLifespan):
    create_flight: Final[Callable[[], Service]]

    pause_points: Final[PausePoints] = field(default_factory=PausePoints, init=False, repr=False)
    paused_on: PausedOn | None = field(init=False, default=None, repr=False)

    on_changed: Final[Emitter] = field(default_factory=Emitter, init=False, repr=False)
    on_state_changed: Final[Emitter[State]] = field(default_factory=Emitter, init=False, repr=False)
    on_advanced: Final[Emitter[LastAction]] = field(default_factory=Emitter, init=False, repr=False)
    on_hit_pause_point: Final[Emitter[PausedOn]] = field(default_factory=Emitter, init=False, repr=False)

    log: logging.Logger = field(init=False, repr=False, default_factory=lambda: logging.prefix("flight.runner"))
    _worker: Worker = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._worker = Worker(
            loop=self._worker_loop,
        )
        self._worker.on_state_changed.add_listener(self.on_state_changed.fire)
        self.on_state_changed.add_listener(lambda _: self.on_changed.fire())
        self.on_advanced.add_listener(lambda _: self.on_changed.fire())
        self.on_hit_pause_point.add_listener(lambda _: self.on_changed.fire())

    @property
    def state(self) -> State:
        return self._worker.state

    @override
    def lifespan(self):
        with lifespan.enter(self._worker):
            yield

    @property
    def flight(self) -> Service:
        return self.create_flight()

    def pause(self, *, wait: Literal[False] | float = 30) -> None:
        self._worker.pause(wait=wait)

    def resume(self):
        self.paused_on = None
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
        self.on_advanced.fire(result)

        if result.type == LastActionType.FLIGHT_DONE:
            self.log.success("flight is done, pausing worker...")
            self._worker.pause()
            return

        if result.board is None or result.placement is None:
            return

        placement = flight.boards[result.board].placements[result.placement]
        context = PauseContext(
            last_action=result,
            placement=placement,
        )

        paused_on = self.pause_points.match(context)

        if paused_on is None:
            return

        self.log.info("pause point hit, pausing worker...", pp=paused_on)
        self.paused_on = paused_on
        self._worker.pause()
        self.on_hit_pause_point.fire(paused_on)
