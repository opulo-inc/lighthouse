# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Emitter, Listen
from glimmer.dogfood.app import calibration as calpkg
from glimmer.dogfood.common import store

from .machine import IMachine
from .model import Check, ViewableItemAndView, ViewableItemKey

type IStore = store.singleton.IStore[Check]


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[Check]]

    def get(self) -> Check: ...


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[IStore]
    machine: Final[IMachine]
    calibration: Final[calpkg.Service]

    on_changed: Final[Emitter[Check]] = field(default_factory=Emitter)
    on_done: Final[Emitter[Check]] = field(default_factory=Emitter)

    def get(self) -> Check:
        return self.store.get()

    @contextmanager
    def _mut(self):
        check = self.get()

        def notify() -> None:
            self.store.save(check)
            self.on_changed.emit(check)

        yield check, notify

        notify()

    def start(self) -> Check:
        with self._mut() as (check, _):
            calibration = self.calibration.get()
            check.start(calibration=calibration)
            return check

    def move_to_park(self) -> Check:
        with self._mut() as (check, notify):
            check.stop_viewing()
            notify()

            self.machine.move_to_park()

            return check

    def view_item(self, key: ViewableItemAndView | ViewableItemKey) -> Check:
        with self._mut() as (check, notify):
            _, view, position = check.start_viewing(key)
            notify()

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
        with self._mut() as (check, _):
            if check.is_viewing:
                self.move_to_park()

            check.confirm()

        self.on_done.emit(check)

        return check
