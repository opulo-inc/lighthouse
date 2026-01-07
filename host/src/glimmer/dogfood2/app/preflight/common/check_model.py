# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final, Self

from glimmer.common.change_notifier import ChangeNotifier
from glimmer.common.events import OneShotEmitter


@dataclass(kw_only=True)
class BaseCheckModel(ChangeNotifier):
    """
    Definitions:
    - "completed" means that the step was actually completed, not skipped or cancelled.
    - "skipped" means that the step was skipped, so not completed and not cancelled.
    - "cancelled" means that the step was cancelled, not not skipped and not cancelled.
    - "done" means that the step was either completed, skipped, or cancelled.
    """

    on_start: Final[OneShotEmitter[Self]] = field(init=False, default_factory=OneShotEmitter)
    on_complete: Final[OneShotEmitter[Self]] = field(init=False, default_factory=OneShotEmitter)
    on_skip: Final[OneShotEmitter[Self]] = field(init=False, default_factory=OneShotEmitter)
    on_cancel: Final[OneShotEmitter[Self]] = field(init=False, default_factory=OneShotEmitter)
    on_done: Final[OneShotEmitter[Self]] = field(init=False, default_factory=OneShotEmitter)

    was_started: bool = field(init=False, default=False)
    was_completed: bool = field(init=False, default=False)
    was_skipped: bool = field(init=False, default=False)
    was_cancelled: bool = field(init=False, default=False)
    is_done: bool = field(init=False, default=False)

    def notify_started(self):
        self.was_started = True
        self.on_start.fire(self)
        self.notify_listeners()

    def notify_completed(self):
        self.was_completed = True
        self.on_complete.fire(self)
        self.notify_done()

    def notify_skipped(self):
        self.was_skipped = True
        self.on_skip.fire(self)
        self.notify_done()

    def notify_cancelled(self):
        self.was_cancelled = True
        self.on_cancel.fire(self)
        self.notify_done()

    def notify_done(self):
        self.is_done = True
        self.on_done.fire(self)
        self.notify_listeners()

    def cancel(self):
        self.notify_cancelled()
