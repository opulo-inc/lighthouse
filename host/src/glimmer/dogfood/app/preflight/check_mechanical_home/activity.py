# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.dogfood.framework import BaseActivity, action

from . import schema as s
from .service import CheckMechanicalHomeService


@dataclass(kw_only=True)
class CheckMechanicalHomeActivity(BaseActivity):
    service: CheckMechanicalHomeService

    def __post_init__(self):
        self.service.add_listener(self.notify_listeners)

    @property
    @override
    def state(self) -> s.CheckMechanicalHome:
        return s.CheckMechanicalHome.from_model(
            self.service.check_mechanical_home,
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
        self.context.pop_activity()

    @action
    def skip(self):
        self.service.skip()
        self.context.pop_activity()
