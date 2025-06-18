# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Main preflight entity/model that manages walking through the workflow and keeping track of the various bits of
state that are needed by activities/views. This is used by the preflight activity."""

from __future__ import annotations

from dataclasses import dataclass, field

from glimmer.common.events import Emitter
from glimmer.dogfood.models.preflight.types import JoggerName

from ._workflow_manager import WorkflowManager
from .types import IProvider, PromptState, State


@dataclass(kw_only=True)
class Preflight:
    provider: IProvider = field(repr=False)
    state: State = field(default_factory=State, init=False, repr=True)
    on_state_changed: Emitter[State] = field(init=False, repr=False, default_factory=Emitter)

    _workflow_manager: WorkflowManager = field(init=False, repr=False)

    def __post_init__(self):
        self._workflow_manager = WorkflowManager(provider=self.provider, state=self.state)
        self._workflow_manager.on_state_changed.event(lambda _: self._notify_state_changed())

    def _notify_state_changed(self) -> None:
        self.on_state_changed.fire(self.state)

    def start_workflow(self) -> None:
        self._workflow_manager.start()

    def cancel_workflow(self) -> None:
        return self._workflow_manager.cancel()

    def cleanup_workflow(self) -> None:
        self._workflow_manager.cancel()

    def answer_prompt(self, answer: str) -> PromptState | None:
        return self._workflow_manager.answer_prompt(answer)

    def on_jog(self, jogger: JoggerName) -> None:
        if self.state.jogger is not None:
            self.state.jogger.was_jogged = True
        self._notify_state_changed()

    def set_fiducial_detection_options(self, *, diameter: float, light_sensitivity: float) -> None:
        fiducial = self.state.check_boards.fiducial
        assert fiducial is not None
        fiducial.light_sensitivity = light_sensitivity
        fiducial.diameter = diameter
        self._notify_state_changed()
