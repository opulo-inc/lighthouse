# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Final, Protocol

from glimmer.common.events import Emitter

from .model import State, Step, StepOutcome, Wizard


class IStepService(Protocol):
    def reset(self) -> Any: ...
    def start(self) -> Any: ...


@dataclass()
class Service[S: StrEnum]:
    """Simple service helper for wizards, providing some common operations"""

    step_services: Mapping[S, IStepService] = field(repr=False, default_factory=dict)

    on_changed: Final[Emitter[Wizard[S]]] = field(default_factory=Emitter, repr=False, init=False)
    on_done: Final[Emitter[Wizard[S]]] = field(default_factory=Emitter, repr=False, init=False)

    _wizard: Wizard[S] = field(init=False, repr=False)

    def __post_init__(self):
        self._wizard = Wizard[S](steps=[Step(name=name) for name in self.step_services])

    def get(self) -> Wizard[S]:
        return self._wizard

    @contextmanager
    def mut(self) -> Generator[Wizard[S]]:
        yield self._wizard
        self.notify()

    def notify(self):
        self.on_changed.emit(self._wizard)

    def reset(self):
        with self.mut() as wizard:
            wizard.reset()

        for step_svc in self.step_services.values():
            step_svc.reset()

    def start(self) -> IStepService | None:
        with self.mut() as wizard:
            wizard.start()

        step_svc = self.current_step_service()

        if step_svc is not None:
            step_svc.start()

        return step_svc

    def current_step_service(self) -> IStepService | None:
        if (step := self._wizard.current_step) is None:
            return None

        return self.step_services.get(step.name, None)

    def handle_step_done(self, step_name: S, outcome: StepOutcome):
        with self.mut() as wizard:
            if wizard.state != State.IN_PROGRESS:
                return

            is_done = wizard.finish_current_step(step_name, outcome)

            if is_done:
                self.on_done.emit(wizard)
                return

        if (next_step_svc := self.current_step_service()) is None:
            return

        next_step_svc.start()

    def cancel(self):
        with self.mut() as wizard:
            wizard.cancel()
        self.on_done.emit(wizard)
