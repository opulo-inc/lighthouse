# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import override

from glimmer.common.change_notifier import ChangeNotifier
from glimmer.common.events import Emitter
from glimmer.dogfood.app.preflight.common.check_repository import ICheckRepository

from . import model
from .step_models import CheckBoard, CheckFeeder, CheckMechanicalHome


@dataclass
class PreflightRepository(ChangeNotifier):
    preflight_: model.Preflight = field(init=False, default_factory=model.Preflight)

    # TODO: See if there's a better way to trigger these than having the service manually do it after save.
    on_check_feeder_complete: Emitter[CheckFeeder] = field(init=False, repr=False, default_factory=Emitter)
    on_check_board_complete: Emitter[CheckBoard] = field(init=False, repr=False, default_factory=Emitter)

    def new(self) -> model.Preflight:
        self.preflight_ = model.Preflight()
        return self.preflight_

    def get(self) -> model.Preflight:
        return self.preflight_

    def save(self):
        self.notify_listeners()

    def for_check_mechanical_home(self) -> ICheckRepository[CheckMechanicalHome]:
        return CheckRepository(parent_=self, getter_=lambda p: p.check_mechanical_home)


@dataclass
class CheckRepository[T](ChangeNotifier, ICheckRepository):
    # TODO: Every instance of this creates a new changenotifier and therefore can leak listeners
    # TODO: It's possible that the parent repository modifies the check and subscribers to this subset are not notified,
    # not sure if that's an actual issue in practice yet, though.

    parent_: PreflightRepository
    getter_: Callable[[model.Preflight], T]

    @override
    def get(self) -> T:
        return self.getter_(self.parent_.get())

    @override
    def save(self) -> None:
        self.parent_.save()
        self.notify_listeners()
