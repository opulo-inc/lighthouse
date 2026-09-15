# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass
from typing import Protocol


class Mode(enum.StrEnum):
    IDLE = "idle"
    PREFLIGHT = "preflight"
    FLIGHT = "flight"


@dataclass
class AppState:
    mode: Mode = Mode.IDLE


class IReader(Protocol):
    def get(self) -> AppState: ...


class IWriter(IReader, Protocol):
    def save(self, value: AppState) -> AppState: ...
