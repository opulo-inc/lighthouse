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
from glimmer.common.events import Emitter
from glimmer.dogfood.app import job

from . import models


@dataclass(repr=False)
class Repository(ChangeNotifier):
    job: Final[job.IRepository]

    on_new: Emitter = field(init=False, default_factory=Emitter)
    on_done: Emitter[models.Outcome] = field(init=False, default_factory=Emitter)

    _flight: models.Flight | None = field(init=False, default=None)
    _lock: threading.Lock = field(init=False, default_factory=threading.Lock)

    def new(self) -> models.Flight:
        # TODO: Check that there is not already an active flight
        with self._lock:
            self._flight = models.Flight(job=self.job.get())
        self.on_new.fire()
        return self._flight

    def get(self) -> models.Flight:
        if self._flight is None:
            msg = "flight has not been created"
            raise RepositoryError(msg)
        return self._flight

    @contextmanager
    def exclusive(self) -> Generator[ExclusiveContext]:
        with self._lock:
            flight = self.get()
            context = ExclusiveContext(
                flight=flight,
                checkpoint=self._checkpoint,
            )

            try:
                yield context
            finally:
                self._save()
                if context.pending_notify_done is not None:
                    self.on_done.fire(context.pending_notify_done)

    def _checkpoint(self):
        self._save()

    def _save(self) -> None:
        self.notify_listeners()


@dataclass(kw_only=True, slots=True, repr=False)
class ExclusiveContext:
    flight: Final[models.Flight]
    checkpoint: Final[Callable[[], None]]
    pending_notify_done: models.Outcome | None = None

    def notify_done(self, outcome: models.Outcome | None) -> None:
        self.pending_notify_done = outcome


class RepositoryError(RuntimeError):
    pass
