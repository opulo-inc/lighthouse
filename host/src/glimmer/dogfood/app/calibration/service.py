# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

from glimmer.common.events import Emitter
from glimmer.dogfood.common import store
from glimmer.pnp import PickAndPlace

from .model import Calibration
from .pnp import from_pnp, to_pnp

type IStore = store.singleton.IStore[Calibration]


@dataclass(kw_only=True)
class Service:
    store: Final[IStore]

    on_changed: Final[Emitter[Calibration]] = field(default_factory=Emitter)

    def get(self) -> Calibration:
        return self.store.get()

    def get_or(self) -> Calibration | None:
        try:
            return self.get()
        except store.DoesNotExistError:
            return None

    def save(self, calibration: Calibration):
        self.store.save(calibration)
        self.on_changed.emit(calibration)

    def copy_from_pnp(self, pnp: PickAndPlace) -> Calibration:
        cal = from_pnp(pnp)
        self.save(cal)
        return cal

    def apply_to_pnp(self, pnp: PickAndPlace) -> Calibration | None:
        if (cal := self.get_or()) is None:
            return None
        to_pnp(cal, pnp)
        return cal
