# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from loglady import CapturedException

from glimmer.common.result import Result, map_either
from glimmer.common.schema import Schema
from glimmer.dogfood.common import rpc

from . import model as m
from .service import Service


@rpc.controller(prefix="setup_wizard.camera_connection")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    rpcsvc: Final[rpc.IService]
    svc: Final[Service]

    def __post_init__(self):
        def notify_changed(check: m.Check):
            self.rpcsvc.notify(
                "setup_wizard.camera_connection",
                Check.from_model(check),
            )

        self.svc.on_changed(notify_changed)

    @rpc.method
    async def get(self) -> Check:
        return Check.from_model(self.svc.get())

    @rpc.method
    def start(self) -> Check:
        check = self.svc.start()
        return Check.from_model(check)

    @rpc.method
    def find(self) -> Check:
        check = self.svc.find()
        return Check.from_model(check)

    @rpc.method
    def connect(self, top_device: str | None, bottom_device: str | None) -> Check:
        check = self.svc.connect(top_device, bottom_device)
        return Check.from_model(check)

    @rpc.method
    def confirm(self) -> Check:
        check = self.svc.confirm()
        return Check.from_model(check)


class Check(Schema, frozen=True):
    state: m.State
    top_device: str | None = None
    bottom_device: str | None = None
    top_status: Result[str | None, CapturedException] | None
    bottom_status: Result[str | None, CapturedException] | None
    is_done: bool
    outcome: m.StepOutcome

    @classmethod
    def from_model(cls, check: m.Check):
        return cls(
            state=check.state,
            top_device=check.top_device,
            bottom_device=check.bottom_device,
            top_status=map_either(
                check.top_status,
                lambda value: value,
                lambda error: CapturedException.create(error, stack_limit=5),
            ),
            bottom_status=map_either(
                check.bottom_status,
                lambda value: value,
                lambda error: CapturedException.create(error, stack_limit=5),
            ),
            is_done=check.is_done,
            outcome=check.outcome,
        )
