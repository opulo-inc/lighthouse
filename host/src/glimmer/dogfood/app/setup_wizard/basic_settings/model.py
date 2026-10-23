# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from typing import ClassVar

from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.checks import BaseCheck, StepOutcome
from glimmer.dogfood.app.settings import SimplifiedSettings, version_defaults


class State(StateEnum):
    INITIAL = enum.auto()
    PENDING = enum.auto()
    DONE = enum.auto()


@dataclass(kw_only=True)
class Check(BaseCheck):
    NAME: ClassVar[str] = "basic_settings"

    state: State = field(init=False, default=State.INITIAL)

    previous_settings: SimplifiedSettings = field(init=False, default_factory=SimplifiedSettings.create_default)

    @property
    def versions(self) -> Sequence[str]:
        return tuple(version_defaults.SETTINGS.keys())

    def start(self, *, existing_settings: SimplifiedSettings):
        self.state = self.state.transition((State.INITIAL,), State.PENDING)
        self.previous_settings = existing_settings

    def select_version(self, *, settings: SimplifiedSettings, version: str | None) -> SimplifiedSettings:
        self.state.assert_in(State.PENDING)

        if version:
            overrides = version_defaults.OVERRIDES.get(version, None)

            if overrides is not None:
                settings = replace(settings, **overrides)

        return settings

    def confirm(self) -> None:
        self.state = self.state.transition(State.PENDING, State.DONE)
        self.outcome = StepOutcome.COMPLETED
