# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final, override

from glimmer.dogfood.framework import BaseActivity, action

from . import schema as s
from .service import CheckMechanicalHomeService


@dataclass(kw_only=True)
class CheckMechanicalHomeActivity(BaseActivity):
    service_factory: Final[Callable[[], CheckMechanicalHomeService]]

    def __post_init__(self):
        # TODO: Once channels are implemented, this should go away
        self.service.repository.add_listener(self.notify_listeners)

    @property
    def service(self) -> CheckMechanicalHomeService:
        return self.service_factory()

    @property
    @override
    def state(self) -> s.CheckMechanicalHome:
        return s.CheckMechanicalHome.from_model(
            self.service.check,
        )

    @override
    def on_start(self):
        self.service.start()

    @action
    def prepare(self):
        self.service.prepare()

    @action
    def home(self):
        self.service.home()

    @action
    def confirm(self):
        self.service.confirm()
        self.context.pop_activity(value="confirmed")

    @action
    def skip(self):
        self.service.skip()
        self.context.pop_activity(value="skipped")

    @action
    def cancel(self):
        self.service.cancel()
        self.context.pop_activity(value="cancelled")
