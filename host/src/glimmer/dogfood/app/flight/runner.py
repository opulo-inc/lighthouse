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

from .models import FailurePoint, LastAction, LastActionType, PausePoint, PausePoints
from .service import Service
from .worker import State, Worker


@dataclass(kw_only=True, slots=True, repr=False)
class Runner(lifespan.SupportsLifespan):
    create_flight: Final[Callable[[], Service]]

    on_advance: Final[Emitter[LastAction]] = field(default_factory=Emitter, init=False, repr=False)

    pause_points: Final[PausePoints] = field(default_factory=PausePoints, init=False, repr=False)
    pause_point: PausePoint | FailurePoint | None = field(init=False, default=None, repr=False)
    on_pause_point: Final[Emitter[PausePoint | FailurePoint]] = field(default_factory=Emitter, init=False, repr=False)

    log: logging.Logger = field(init=False, repr=False, default_factory=lambda: logging.prefix("flight.runner"))
    _worker: Worker = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._worker = Worker(
            loop=self._worker_loop,
        )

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
        self.pause_point = None
        self._worker.resume()

    def _worker_loop(self) -> None:
        self.pause_point = None

        self.log.debug("advancing flight...")

        flight = self.flight.advance()
        result = flight.last_action

        if result is None:
            self.log.warn("advance() returned None, assuming flight is done")
            self._worker.pause()
            return

        self.log.info(f"flight advanced: {result.description}")

        self.advance_result = result
        self.on_advance.fire(result)

        if result.type == LastActionType.FLIGHT_DONE:
            self.log.success("flight is done, pausing worker...")
            self._worker.pause()
            return

        if (placement := flight.current_placement) is None:
            return

        pp = self.pause_points.matches(
            placement.job.board.name,
            placement.job.name,
            placement.job.part or "",
            placement.state,
        )

        if pp is None:
            return

        self.log.info("pause point hit, pausing worker...", pp=pp)
        self.pause_point = pp
        self._worker.pause()
        self.on_pause_point.fire(pp)
