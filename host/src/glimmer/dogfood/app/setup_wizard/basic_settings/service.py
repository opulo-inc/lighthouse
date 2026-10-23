# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Emitter, Listen
from glimmer.dogfood.app import settings

from .model import Check


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[Check]]

    def get(self) -> Check: ...


@dataclass(kw_only=True, slots=True)
class Service:
    settings: Final[settings.Service]

    on_changed: Final[Emitter[Check]] = field(default_factory=Emitter)
    on_done: Final[Emitter[Check]] = field(default_factory=Emitter)

    _check: Check = field(init=False, repr=False, default_factory=Check)

    def get(self) -> Check:
        return self._check

    @contextmanager
    def _mut(self) -> Generator[Check]:
        yield self._check
        self._notify()

    def _notify(self):
        self.on_changed.emit(self._check)

    def reset(self):
        self._check = Check()
        self._notify()

    def start(self) -> Check:
        with self._mut() as check:
            settings = self.settings.simplified()
            check.start(existing_settings=settings)
            return check

    def select_version(self, version: str | None) -> Check:
        with self._mut() as check:
            settings = check.select_version(
                settings=self.settings.simplified(),
                version=version,
            )
            self.settings.save_and_apply(settings)
            return check

    def confirm(self) -> Check:
        with self._mut() as check:
            check.confirm()

        self.on_done.emit(check)
        return check
