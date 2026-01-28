# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from loglady import CapturedException

from glimmer.common.result import Result, map_either
from glimmer.common.schema import Schema
from glimmer.dogfood.app.preflight.check import Outcome
from glimmer.dogfood.common import rpc

from . import model as m
from .service import Repository, Service


def setup(
    *,
    rpc: rpc.Registrar,
    repository: Repository,
    create_service: Callable[[], Service],
):
    rpc.register(
        controller=Controller(
            create_service=create_service,
        ),
    )

    def handle_changed():
        if (check := repository.optional()) is None:
            return
        rpc.notify(
            "preflight.mechanical_home",
            [Check.from_model(check)],
        )

    repository.add_listener(handle_changed)


@rpc.controller(prefix="preflight.mechanical_home")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    create_service: Final[Callable[[], Service]]

    @property
    def service(self) -> Service:
        return self.create_service()

    @rpc.method
    async def get(self) -> Check | None:
        if (check := self.service.get()) is None:
            return None
        return Check.from_model(check)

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
