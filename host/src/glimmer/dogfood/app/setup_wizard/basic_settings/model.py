# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import ClassVar

from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.checks import BaseCheck, Outcome
from glimmer.dogfood.app.settings import SimplifiedSettings, version_defaults


class State(StateEnum):
    INITIAL = enum.auto()
    SELECT_VERSION = enum.auto()
    MODIFY_SETTINGS = enum.auto()
    DONE = enum.auto()


@dataclass(kw_only=True)
class Check(BaseCheck):
    NAME: ClassVar[str] = "basic_settings"

    state: State = field(init=False, default=State.INITIAL)

    previous_settings: SimplifiedSettings = field(init=False, default_factory=SimplifiedSettings.create_default)
    version: str | None = field(init=False, default=None)

    @property
    def versions(self) -> Sequence[str]:
        return tuple(version_defaults.SETTINGS.keys())

    @property
    def version_overrides(self) -> Mapping | None:
        if self.version is None:
            return None
        return version_defaults.OVERRIDES.get(self.version, None)

    def start(self, *, existing_settings: SimplifiedSettings):
        self.state = self.state.transition((State.INITIAL,), State.SELECT_VERSION)
        self.previous_settings = existing_settings
        self.version = None

    def select_version(self, *, settings: SimplifiedSettings, version: str | None) -> SimplifiedSettings:
        self.state = self.state.transition((State.SELECT_VERSION, State.MODIFY_SETTINGS), State.MODIFY_SETTINGS)
        self.version = version

        if overrides := self.version_overrides:
            settings = replace(settings, **overrides)

        return settings

    def confirm(self) -> None:
        self.state = self.state.transition(State.MODIFY_SETTINGS, State.DONE)
        self.outcome = Outcome.COMPLETED
