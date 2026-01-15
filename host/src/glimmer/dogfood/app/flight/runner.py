# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Final, Literal, override

from glimmer.common.events import Emitter
from glimmer.dogfood.common.lifespan import SupportsLifespan, lifespan

from .service import AdvanceResult, Service
from .worker import State, Worker


@dataclass(kw_only=True, slots=True)
class Runner(SupportsLifespan):
    create_service: Final[Callable[[], Service]]

    on_advance: Final[Emitter[AdvanceResult]] = field(default_factory=Emitter, init=False, repr=False)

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
        with lifespan(self._worker):
            yield

    @property
    def service(self) -> Service:
        return self.create_service()

    def pause(self, *, wait: Literal[False] | float = 30) -> None:
        self._worker.pause(wait=wait)

    def resume(self):
        self._worker.resume()

    def _worker_loop(self) -> None:
        result = self.service.advance()
        self.on_advance.fire(result)
