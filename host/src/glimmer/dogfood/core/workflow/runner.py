# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Callable, Generator
from dataclasses import dataclass
from typing import cast

from . import base_runner
from .types import IAction, IEvent, Workflow, iscontinuableaction


@dataclass
class Runner[WorkflowT: Workflow, EventT: IEvent = IEvent, ActionT: IAction = IAction](
    base_runner.BaseRunner[WorkflowT, EventT, ActionT]
):
    def last_action_continue_event(self) -> EventT | None:
        """Returns the continue event of the last action, if it exists."""
        action = self.last_action
        if not iscontinuableaction(action):
            return None
        return cast(EventT, action.continue_event)

    def continue_once(self) -> ActionT | None:
        event = self.last_action_continue_event()
        return self.step(event)

    def continue_until_end(self) -> Generator[ActionT]:
        while True:
            action = self.continue_once()

            if action is None:
                return

            yield action

    def continue_until(self, predicate: Callable[[ActionT], bool] = lambda _: False) -> Generator[ActionT]:
        for action in self.continue_until_end():
            yield action
            if predicate(action):
                return
