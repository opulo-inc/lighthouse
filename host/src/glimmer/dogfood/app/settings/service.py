# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from contextlib import contextmanager, suppress
from dataclasses import InitVar, dataclass, field
from pathlib import Path
from typing import Final

from loglady import CapturedException

from glimmer.common.events import Emitter
from glimmer.common.result import Result, map_ok
from glimmer.dogfood.common import store

from . import toml
from .applier import IApplier, create_applier_stub
from .model import ApplyActions, ApplyResult, FullSettings, SettingsState, SimplifiedSettings


@dataclass(kw_only=True)
class Service:
    path: InitVar[Path]
    applier: IApplier = field(default_factory=create_applier_stub)

    on_changed: Final[Emitter[SettingsState]] = field(init=False, repr=False, default_factory=Emitter)

    _state: SettingsState = field(init=False, repr=False, default_factory=SettingsState)
    _file_store: store.singleton.IStore[FullSettings] = field(init=False, repr=False)

    def __post_init__(self, path: Path):
        self._file_store = store.singleton.FileStore(
            path=path,
            encode_to=toml.encoder.encode_to,
            decode_from=toml.decoder.decode_from,
        )
        self._load_full()

    @contextmanager
    def _mut(self):
        yield self._state
        self.notify()

    def notify(self):
        self.on_changed.emit(self._state)

    # Simplified methods

    def get(self) -> SettingsState:
        return self._state

    def simplified(self) -> SimplifiedSettings:
        return self._state.simplified

    def save(self, simplified: SimplifiedSettings) -> SettingsState:
        """Saves but does not immediately apply settings"""

        with self._mut() as state:
            full = state.update_from_simplified(simplified)
            self._save_full(full)

        return self._state

    def apply(
        self, simplified: SimplifiedSettings, *, all: bool = False
    ) -> Result[SimplifiedSettings, CapturedException]:
        with self._mut() as state:
            full = state.update_from_simplified(simplified)
            apply_result = self._apply_full(full, all=all)
            return map_ok(apply_result, lambda _: state.simplified)

    def save_and_apply(self, simplified: SimplifiedSettings) -> Result[SimplifiedSettings, CapturedException]:
        """Saves and applies changed settings"""
        self.save(simplified)
        result = self.save_and_apply_full(self._state.full)
        return map_ok(result, lambda _: self._state.simplified)

    def reload_and_apply(self) -> ApplyResult:
        full = self._load_full() or self._state.full
        self._state.add_pending_actions(ApplyActions.all())
        return self.save_and_apply_full(full)

    def has_settings_file(self) -> bool:
        with suppress(store.DoesNotExistError):
            self._file_store.get()
            return True
        return False

    # Legacy full settings methods
    # TODO: Eventually these should be removed when services no longer need them.

    def get_full(self) -> FullSettings:
        if (settings := self._load_full()) is not None:
            return settings
        return FullSettings()

    def _load_full(self) -> FullSettings | None:
        with self._mut() as state, suppress(store.DoesNotExistError):
            state.full = self._file_store.get()
            return state.full
        return None

    def _save_full(self, settings: FullSettings):
        with self._mut() as state:
            self._file_store.save(settings)
            state.full = settings
        return settings

    def _apply_full(self, settings: FullSettings, *, all: bool = False) -> ApplyResult:
        with self._mut() as state:
            state.full = settings
            actions = state.start_apply()
            if all:
                actions = ApplyActions.all()
            apply_result = self.applier(settings, actions)
            result = state.finish_apply(apply_result)
            return result

    def save_and_apply_full(self, settings: FullSettings) -> ApplyResult:
        self._save_full(settings)
        return self._apply_full(settings)
