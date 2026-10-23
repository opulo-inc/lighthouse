# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Emitter, Listen
from glimmer.dogfood.app import job as jobpkg
from glimmer.dogfood.app import settings as settingspkg

from .machine import IMachine
from .model import Check, ViewableItemAndView, ViewableItemKey


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[Check]]

    def get(self) -> Check: ...


@dataclass(kw_only=True, slots=True)
class Service:
    machine: Final[IMachine]
    settings: Final[settingspkg.Service]
    job: Final[jobpkg.Service]

    on_changed: Final[Emitter[Check]] = field(default_factory=Emitter)
    on_done: Final[Emitter[Check]] = field(default_factory=Emitter)
    _check: Check = field(init=False, repr=False, default_factory=Check)

    def get(self) -> Check:
        return self._check

    @contextmanager
    def _mut(self):
        yield self._check
        self._notify()

    def _notify(self):
        self.on_changed.emit(self._check)

    def reset(self):
        self._check = Check(job=self.job.get())
        self.on_changed.emit(self._check)

    def start(self) -> Check:
        with self._mut() as check:
            settings = self.settings.simplified()
            check.start(settings=settings)
            return check

    def move_to_park(self) -> Check:
        with self._mut() as check:
            check.stop_viewing()
            self._notify()

            self.machine.move_to_park()

            return check

    def view_item(self, key: ViewableItemAndView | ViewableItemKey) -> Check:
        with self._mut() as check:
            _, view, position = check.start_viewing(key)
            self._notify()

            if position is None:
                self.move_to_park()
                return check

            match view:
                case "head":
                    self.machine.move_head(
                        position.xy,
                    )
                case "left" | "right":
                    self.machine.move_nozzle(
                        view,
                        position,
                    )

            return check

    def confirm(self) -> Check:
        with self._mut() as check:
            if check.is_viewing:
                self.move_to_park()

            check.confirm()

        self.on_done.emit(check)

        return check
