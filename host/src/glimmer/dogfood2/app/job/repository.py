# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.common.change_notifier import ChangeNotifier, IListenable

from .models import Job


class IRepository(IListenable, Protocol):
    def load(self): ...
    def get(self) -> Job: ...
    def save(self): ...


class RepositoryError(RuntimeError):
    pass


@dataclass
class RepositoryStub(ChangeNotifier, IRepository):
    job_: Job = field(default_factory=Job)
    save_count_: int = field(init=False, default=0)

    @classmethod
    def create(cls, other: IRepository):
        return cls(job_=other.get())

    @override
    def load(self):
        pass

    @override
    def get(self) -> Job:
        return self.job_

    @override
    def save(self):
        self.save_count_ += 1
        self.notify_listeners()
