# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from dataclasses import dataclass, field

from glimmer.common.aio import suspend_resume

from .types import IAction, IEvent, Workflow


async def suspend(action: IAction) -> IEvent:
    """Suspends the current workflow and wait to be resumed."""
    return await suspend_resume.suspend(action)


@dataclass
class BaseRunner[WorkflowT: Workflow, EventT: IEvent = IEvent, ActionT: IAction = IAction]:
    workflow: WorkflowT
    last_event: EventT | None = field(default=None, init=False)
    last_action: ActionT | None = field(default=None, init=False)

    _suspend_resume: suspend_resume.SuspendResumeHelper[ActionT, EventT, None] = field(init=False)

    def __post_init__(self):
        self._suspend_resume = suspend_resume.SuspendResumeHelper(self._run(), loop="new")

    def __del__(self):
        self._suspend_resume.cancel()

    async def _run(self):
        return await self.workflow()

    def start(self) -> ActionT | None:
        return self.step(None)

    def step(self, event: EventT | None) -> ActionT | None:
        self.last_event = event

        if event is None:
            action = self._suspend_resume.step()
        else:
            action = self._suspend_resume.step(event)

        self.last_action = action

        return self.last_action

    def started(self) -> bool:
        return self._suspend_resume.started()

    def cancel(self):
        self._suspend_resume.cancel()

    def done(self):
        return self._suspend_resume.done()

    def complete(self):
        return self._suspend_resume.complete()

    def cancelled(self):
        return self._suspend_resume.cancelled()

    def suspended(self):
        return self._suspend_resume.suspended()
