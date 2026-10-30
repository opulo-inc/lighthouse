# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass

from glimmer.common.statemachine import StateEnum


class Mode(StateEnum):
    INITIALIZING = enum.auto()
    EDIT_SETTINGS = enum.auto()
    SETUP_WIZARD = enum.auto()
    MANAGE_PROJECTS = enum.auto()
    EDIT_JOB = enum.auto()
    PREFLIGHT = enum.auto()
    FLIGHT = enum.auto()


@dataclass
class AppState:
    mode: Mode = Mode.INITIALIZING
