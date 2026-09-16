# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Protocol

from glimmer.common.events import Emitter
from glimmer.dogfood.common import store as storepkg
from glimmer.pnp import PickAndPlace

from .model import Calibration, IReader, IWriter
from .pnp import from_pnp, to_pnp


class RO(Protocol):
    calibration: Final[IReader]


class RW(Protocol):
    calibration: Final[IWriter]


class IDatastore(storepkg.IDatastore[RO, RW], Protocol):
    pass


@dataclass(kw_only=True)
class Service:
    datastore: Final[IDatastore]
    on_changed: Final[Emitter[Calibration]]

    def get(self) -> Calibration:
        with self.datastore.ro() as ds:
            return ds.calibration.get()

    def get_or(self) -> Calibration | None:
        try:
            return self.get()
        except storepkg.DoesNotExistError:
            return None

    def save(self, calibration: Calibration):
        with self.datastore.rw() as ds:
            ds.calibration.save(calibration)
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
