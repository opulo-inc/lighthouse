# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from contextlib import suppress
from dataclasses import InitVar, dataclass, field
from pathlib import Path
from typing import Final, Protocol

from glimmer.common.events import Emitter
from glimmer.common.result import Ok, Result
from glimmer.dogfood.common import store

from . import toml
from .applier import IApplier, create_applier_stub
from .model import ApplyActions, FullSettings, SimplifiedSettings


class IReadOnlyService(Protocol):
    on_changed: Final[Emitter[SimplifiedSettings]]

    def get(self) -> SimplifiedSettings: ...


@dataclass(kw_only=True)
class Service:
    path: InitVar[Path]
    applier: IApplier = field(default_factory=create_applier_stub)

    on_changed: Final[Emitter[SimplifiedSettings]] = field(init=False, repr=False, default_factory=Emitter)

    _file_store: store.singleton.IStore[FullSettings] = field(init=False, repr=False)

    def __post_init__(self, path: Path):
        self._file_store = store.singleton.FileStore(
            path=path,
            encode_to=toml.encoder.encode_to,
            decode_from=toml.decoder.decode_from,
        )

    # Simplified methods

    def get(self) -> SimplifiedSettings:
        return SimplifiedSettings.create_from_settings(self.get_full())

    def save(self, simplified: SimplifiedSettings) -> tuple[SimplifiedSettings, ApplyActions]:
        """Saves but does not immediately apply settings"""
        full = self.get_full()
        result = simplified.apply(full)
        self.save_full(full)
        return self.get(), result

    def save_and_apply(self, simplified: SimplifiedSettings) -> Result[SimplifiedSettings, ExceptionGroup]:
        """Saves and applies changed settings"""
        _, apply_result = self.save(simplified)
        result = self.apply_full(self.get_full(), apply_result)

        match result:
            case Ok():
                return Ok(self.get())
            case _:
                return result

    def reload_and_apply(self) -> Result[None, ExceptionGroup]:
        full = self.get_full()
        return self.apply_full(full, ApplyActions.all())

    # Legacy full settings methods
    # TODO: Eventually these should be removed when services no longer need them.

    def load_full(self) -> FullSettings | None:
        with suppress(store.DoesNotExistError):
            return self._file_store.get()
        return None

    def get_full(self) -> FullSettings:
        if (settings := self.load_full()) is not None:
            return settings
        return FullSettings()

    def save_full(self, settings: FullSettings):
        self._file_store.save(settings)
        self.on_changed.emit(SimplifiedSettings.create_from_settings(settings))
        return settings

    def apply_full(self, full: FullSettings, actions: ApplyActions | None = None) -> Result[None, ExceptionGroup]:
        return self.applier(full, actions or ApplyActions.all())
