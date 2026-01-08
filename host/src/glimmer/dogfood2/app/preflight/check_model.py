# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(kw_only=True)
class BaseCheckModel:
    """
    Definitions:
    - "completed" means that the step was actually completed, not skipped or cancelled.
    - "skipped" means that the step was skipped, so not completed and not cancelled.
    - "cancelled" means that the step was cancelled, not not skipped and not cancelled.
    - "done" means that the step was either completed, skipped, or cancelled.
    """

    was_started: bool = field(init=False, default=False)
    was_completed: bool = field(init=False, default=False)
    was_skipped: bool = field(init=False, default=False)
    was_cancelled: bool = field(init=False, default=False)

    @property
    def step_name(self) -> str:
        return self.__class__.__module__

    @property
    def is_done(self) -> bool:
        return self.was_cancelled or self.was_completed or self.was_skipped

    def mark_started(self):
        self.was_started = True

    def mark_completed(self):
        self.was_completed = True

    def mark_skipped(self):
        self.was_skipped = True

    def mark_cancelled(self):
        self.was_cancelled = True
