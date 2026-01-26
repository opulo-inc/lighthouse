# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field

from glimmer.common.change_notifier import ChangeNotifier


class Mode(enum.StrEnum):
    IDLE = "idle"
    PREFLIGHT = "preflight"
    FLIGHT = "flight"


@dataclass
class AppState:
    mode: Mode = Mode.IDLE


@dataclass(repr=False)
class Repository(ChangeNotifier):
    _app: AppState = field(init=False, default_factory=AppState)

    def get(self) -> AppState:
        return self._app

    def save(self) -> None:
        self.notify_listeners()
