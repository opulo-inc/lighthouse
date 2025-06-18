# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Workflow manager wrangles together the workflow, it's actions, it's runner, and the prompt model. This is used by
the preflight entity."""

from __future__ import annotations

from collections.abc import Generator
from dataclasses import dataclass, field
from typing import override

from glimmer.common.events import Emitter
from glimmer.dogfood.core import workflow
from glimmer.dogfood.models.preflight._workflow_actions import WorkflowActions

from ._prompt import Prompt
from ._prompt import State as PromptState
from ._workflow_steps import WorkflowSteps
from .types import IProvider, State


@dataclass(kw_only=True)
class WorkflowManager:
    provider: IProvider = field(repr=False)
    state: State = field()

    runner: _WorkflowRunner = field(init=False, repr=False)
    prompt: Prompt = field(repr=False, default_factory=Prompt)
    actions: WorkflowActions = field(init=False, repr=False)

    on_state_changed: Emitter[State] = field(init=False, repr=False, default_factory=Emitter)

    def __post_init__(self):
        self.actions = WorkflowActions(provider=self.provider, state=self.state)
        self.actions.on_state_changed.event(lambda _: self.notify_state_changed())

        self.runner = _WorkflowRunner(workflow=WorkflowSteps(actions=self.actions, prompt=self.prompt))
        self.runner.on_action.event(self._handle_on_action)

    def notify_state_changed(self):
        self.state.prompt = self.prompt.state
        self.on_state_changed.fire(self.state)

    def _handle_on_action(self, action: workflow.IAction | None):
        self.state.action = action
        self.notify_state_changed()

    def start(self) -> None:
        self.runner.start()
        for _ in self._continue_until_prompt():
            pass
        self.notify_state_changed()

    def cancel(self) -> None:
        if not self.runner.complete():
            self.runner.cancel()

        self.notify_state_changed()

    def answer_prompt(self, answer: str) -> PromptState:
        self.prompt.answer(answer)
        for _ in self._continue_until_prompt():
            pass

        return self.prompt.state

    def _continue_until_prompt(self) -> Generator[workflow.HandlerAction]:
        yield from self.runner.continue_until(lambda a: workflow.ishandleraction(a, name="prompt:suspend"))


@dataclass()
class _WorkflowRunner(workflow.Runner[WorkflowSteps, workflow.IEvent, workflow.HandlerAction]):
    on_action: Emitter[workflow.IAction | None] = field(init=False, repr=False, default_factory=Emitter)

    @override
    def step(self, event):
        action = super().step(event)
        self.on_action.fire(action)
        return action
