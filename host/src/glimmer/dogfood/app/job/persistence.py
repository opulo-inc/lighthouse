# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, override

from .models import Job


class IPersistence(Protocol):
    def load(self, name: str) -> Job: ...
    def save(self, job: Job) -> Job: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class NullPersistence(IPersistence):
    @override
    def load(self, name: str) -> Job:
        raise NotImplementedError

    @override
    def save(self, job: Job) -> Job:
        raise NotImplementedError
