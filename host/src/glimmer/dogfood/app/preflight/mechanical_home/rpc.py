# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass
from typing import Final

from loglady import CapturedException

from glimmer.common.event_stream import stream
from glimmer.common.result import Result, map_either
from glimmer.common.schema import Schema
from glimmer.dogfood.app.preflight.check import Outcome, SavedEvent
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store import NotFoundError

from . import model as m
from .service import Service


@rpc.controller(prefix="preflight.mechanical_home")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    create_service: Final[Callable[[], Service]]

    @property
    def service(self) -> Service:
        return self.create_service()

    @rpc.notifier
    async def changed(self):
        yield await self.get()

        def transformer(event: SavedEvent[m.Check]) -> Check:
            return Check.from_model(event.check)

        with stream(self.service.store.on_saved, transformer=transformer) as events:
            async for saved in events:
                yield saved

    @rpc.method
    async def get(self) -> Check | None:
        with suppress(NotFoundError):
            return Check.from_model(self.service.get())
        return None

    @rpc.method
    def start(self) -> Check:
        check = self.service.start()
        return Check.from_model(check)

    @rpc.method
    def prepare(self) -> Check:
        check = self.service.prepare()
        return Check.from_model(check)

    @rpc.method
    def home(self) -> Check:
        check = self.service.home()
        return Check.from_model(check)

    @rpc.method
    def confirm(self) -> Check:
        check = self.service.confirm()
        return Check.from_model(check)

    @rpc.method
    def skip(self) -> Check:
        check = self.service.skip()
        return Check.from_model(check)


class Check(Schema, frozen=True):
    is_optional: bool
    state: m.State
    result: Result[None, CapturedException] | None
    is_done: bool
    outcome: Outcome

    @classmethod
    def from_model(cls, check: m.Check):
        return cls(
            is_optional=check.is_optional,
            state=check.state,
            result=map_either(
                check.result, lambda value: value, lambda error: CapturedException.create(error, stack_limit=5)
            )
            if check.result is not None
            else None,
            is_done=check.is_done,
            outcome=check.outcome,
        )
