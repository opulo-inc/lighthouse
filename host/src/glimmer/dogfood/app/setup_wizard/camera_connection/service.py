# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Emitter, Listen
from glimmer.dogfood.app import settings
from glimmer.dogfood.common import store

from .machine import IMachine
from .model import Check

type IStore = store.singleton.IStore[Check]


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[Check]]

    def get(self) -> Check: ...


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[IStore]
    machine: Final[IMachine]
    settings: Final[settings.Service]

    on_changed: Final[Emitter[Check]] = field(default_factory=Emitter)
    on_done: Final[Emitter[Check]] = field(default_factory=Emitter)

    def get(self) -> Check:
        return self.store.get()

    @contextmanager
    def _mut(self) -> Generator[tuple[Check, Callable[[], None]]]:
        check = self.get()

        def notify():
            self.store.save(check)
            self.on_changed.emit(check)

        yield check, notify

        notify()

    def start(self) -> Check:
        with self._mut() as (check, notify):
            settings = self.settings.simplified()
            top_device = settings.top_camera_device
            bottom_device = settings.bottom_camera_device
            top_status = self.machine.top_camera_status()
            bottom_status = self.machine.bottom_camera_status()

            check.start(
                top_device=top_device,
                top_status=top_status,
                bottom_device=bottom_device,
                bottom_status=bottom_status,
            )
            notify()

            return check

    def connect(self, top_device: str | None = None, bottom_device: str | None = None) -> Check:
        with self._mut() as (check, notify):
            check.start_connecting(top_device=top_device, bottom_device=bottom_device)
            notify()

            top_status = self.machine.connect_top_camera(top_device)
            bottom_status = self.machine.connect_bottom_camera(bottom_device)

            check.finish_connecting(top_status=top_status, bottom_status=bottom_status)
            return check

    def confirm(self) -> Check:
        with self._mut() as (check, _):
            check.confirm()

            settings = self.settings.simplified()
            settings.top_camera_device = check.top_device
            settings.bottom_camera_device = check.bottom_device
            self.settings.save(settings)

        self.on_done.emit(check)

        return check
