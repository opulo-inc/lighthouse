# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.events import Emitter
from glimmer.dogfood.app import settings

from .machine import IMachine
from .model import Check


@dataclass(kw_only=True, slots=True)
class Service:
    machine: Final[IMachine]
    settings: Final[settings.Service]
    autoconfig: Final[settings.Autoconfig]

    on_changed: Final[Emitter[Check]] = field(default_factory=Emitter)
    on_done: Final[Emitter[Check]] = field(default_factory=Emitter)

    _check: Check = field(init=False, repr=False, default_factory=Check)

    def get(self) -> Check:
        return self._check

    @contextmanager
    def _mut(self) -> Generator[Check]:
        yield self._check
        self._notify()

    def _notify(self):
        self.on_changed.emit(self._check)

    def reset(self):
        self._check = Check()
        self._notify()

    def start(self) -> Check:
        with self._mut() as check:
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

            return check

    def find(self):
        top_device = self.autoconfig.find_camera("top")
        bottom_device = self.autoconfig.find_camera("bottom")
        return self.connect(top_device=top_device, bottom_device=bottom_device)

    def connect(self, top_device: str | None = None, bottom_device: str | None = None) -> Check:
        with self._mut() as check:
            check.start_connecting(top_device=top_device, bottom_device=bottom_device)
            self._notify()

            settings = self.settings.simplified()
            settings.top_camera_device = top_device
            settings.bottom_camera_device = bottom_device
            self.settings.apply(settings)

            top_status = self.machine.top_camera_status()
            bottom_status = self.machine.bottom_camera_status()

            check.finish_connecting(top_status=top_status, bottom_status=bottom_status)
            return check

    def confirm(self) -> Check:
        with self._mut() as check:
            check.confirm()
            self.settings.save(self.settings.simplified())

        self.on_done.emit(check)

        return check
