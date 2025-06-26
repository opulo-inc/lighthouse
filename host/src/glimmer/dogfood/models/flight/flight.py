# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from dataclasses import dataclass, field

from glimmer.common.events import Emitter
from glimmer.common.geometry import AngleOrDegrees, Vec2Like, Vec3Like

from ._workflow_manager import WorkflowManager
from .types import IProvider, PromptState, State


@dataclass(kw_only=True)
class Flight:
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

    def answer_prompt(self, answer: str) -> PromptState:
        return self._workflow_manager.answer_prompt(answer)

    def jog_xyr(self, xy: Vec2Like, r: AngleOrDegrees):
        jogger = self._workflow_manager.actions.jogger
        assert jogger is not None
        jogger.jog_xyr(xy, r)

    def jog_xyz(self, xyz: Vec3Like):
        jogger = self._workflow_manager.actions.jogger
        assert jogger is not None
        jogger.jog_xyz(xyz)

    def set_part_detection_options(self, light_sensitivity: float):
        assert self.state.part
        self.state.part.light_sensitivity = light_sensitivity
        self._notify_state_changed()
