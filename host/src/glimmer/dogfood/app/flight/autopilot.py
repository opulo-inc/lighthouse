# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final, Literal, Protocol, override

from glimmer.common import lifespan, logging
from glimmer.common.events import Emitter

from .model import LastAction, LastActionType, PauseContext, PausedOn
from .service import Service
from .worker import State as AutopilotState
from .worker import Worker


class IReadOnlyAutopilot(Protocol):
    @property
    def state(self) -> AutopilotState: ...

    on_advanced: Final[Emitter[LastAction]]
    on_state_changed: Final[Emitter[AutopilotState]]


@dataclass(kw_only=True, slots=True, repr=False)
class Autopilot(lifespan.SupportsLifespan):
    flight: Final[Service]

    on_advanced: Final[Emitter[LastAction]] = field(repr=False, default_factory=Emitter)
    on_state_changed: Final[Emitter[AutopilotState]] = field(repr=False, default_factory=Emitter)

    _worker: Worker = field(init=False, repr=False)

    log: logging.Logger = field(init=False, repr=False, default_factory=lambda: logging.named("autopilot"))

    def __post_init__(self) -> None:
        self._worker = Worker(loop=self._worker_loop)
        self._worker.on_state_changed(self.on_state_changed.emit)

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
        log = self.log
        worker = self._worker

        log.debug("acquiring flight service context...")

        with self.flight.lock() as svc:
            log.debug("advancing...")

            flight = svc.advance()
            result = flight.last_action

            if result is None:
                log.warn("advance() returned None, assuming flight is done")
                worker.pause()
                return

            log.info(f"advanced: {result.description}")

            self.advance_result = result
            self.on_advanced.emit(result)

            if result.type == LastActionType.DONE:
                log.success("flight is done, pausing autopilot...")
                worker.pause()
                return

            # TODO: This logic for matching pause points should be moved into the flight service, if not the majority
            # of the logic here.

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

            log.info("pause point hit, pausing autopilot...", pp=paused_on)

            svc.set_paused_on(paused_on)

        self._worker.pause()
