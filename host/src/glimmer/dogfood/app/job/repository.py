# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import field
from typing import Protocol, override

from glimmer.common.change_notifier import ChangeNotifier, IListenable

from .models import Job


class IRepository(IListenable, Protocol):
    def get(self) -> Job: ...
    def save(self, job: Job): ...


class StubRepository(ChangeNotifier, IRepository):
    job: Job = field(default_factory=Job)

    @override
    def get(self) -> Job:
        return self.job

    @override
    def save(self, job: Job):
        self.job = job
        self.notify_listeners()
