# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import threading
from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier
from glimmer.dogfood.app import job

from . import models


@dataclass(repr=False)
class Repository(ChangeNotifier):
    job: Final[job.IRepository]

    _flight: models.Flight | None = field(init=False, default=None)
    _lock: threading.Lock = field(init=False, default_factory=threading.Lock)

    def new(self) -> models.Flight:
        # TODO: Check that there is not already an active flight
        with self._lock:
            self._flight = models.Flight(job=self.job.get())
        return self._flight

    def get(self) -> models.Flight:
        if self._flight is None:
            msg = "flight has not been created"
            raise RepositoryError(msg)
        return self._flight

    @contextmanager
    def exclusive(self) -> Generator[ExclusiveContext]:
        with self._lock:
            try:
                flight = self.get()
                yield ExclusiveContext(
                    flight=flight,
                    checkpoint=self._checkpoint,
                )
            finally:
                self._save()

    def _checkpoint(self):
        self._save()

    def _save(self) -> None:
        self.notify_listeners()


@dataclass(kw_only=True, slots=True, repr=False, frozen=True)
class ExclusiveContext:
    flight: Final[models.Flight]
    checkpoint: Final[Callable[[], None]]


class RepositoryError(RuntimeError):
    pass
