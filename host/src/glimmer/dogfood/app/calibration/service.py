# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final

from glimmer.common.events import Emitter
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.common import store
from glimmer.pnp import PickAndPlace

from . import toml
from .model import Calibration
from .pnp import from_pnp, to_pnp

type IStore = store.singleton.IStore[Calibration]


class ApplyOutcome(StateEnum):
    DEFAULT = enum.auto()
    LOADED = enum.auto()


@dataclass(kw_only=True)
class Service:
    store: Final[IStore]

    on_changed: Final[Emitter[Calibration]] = field(repr=False, default_factory=Emitter)

    @classmethod
    def create_with_state_path(cls, state_path: Path):
        return cls(
            store=store.singleton.FileStore(
                path=state_path / "calibration.toml",
                encode_to=toml.encoder.encode_to,
                decode_from=toml.decoder.decode_from,
            ),
        )

    @classmethod
    def create_with_memory_store(cls, calibration: Calibration):
        return cls(
            store=store.singleton.MemoryStore(calibration),
        )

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

    def apply(self, pnp: PickAndPlace) -> ApplyOutcome:
        try:
            outcome = ApplyOutcome.LOADED
            cal = self.store.get()
        except store.DoesNotExistError:
            outcome = ApplyOutcome.DEFAULT
            cal = from_pnp(pnp)
            self.save(cal)

        to_pnp(cal, pnp)

        return outcome
