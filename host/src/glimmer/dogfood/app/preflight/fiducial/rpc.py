# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator, Callable
from contextlib import suppress
from dataclasses import dataclass
from typing import Final, Protocol

from glimmer.common.geometry import Vec2
from glimmer.common.schema import Schema
from glimmer.dogfood.app.preflight import measurement
from glimmer.dogfood.app.preflight.check import Outcome
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.datastore import DoesNotExistError

from . import model as m
from .service import Service


class SavedStreamCreator(Protocol):
    def __call__(self, transformer: Callable[[m.Check], Check]) -> AsyncGenerator[Check]: ...


@rpc.controller(prefix="preflight.fiducial")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    create_service: Final[Callable[[], Service]]

    # NOTE: This is handled separately from `store` since fiducial.Check items don't typically live at the top level
    # of the datastore. Instead, they're nested under some other item (e.g. BoardCheck) that represents the overall
    # state of the board. This is provided by `boards.rpc` when nested under boards.
    create_saved_stream: Final[SavedStreamCreator]

    @property
    def service(self) -> Service:
        return self.create_service()

    @rpc.notifier
    async def changed(self) -> AsyncGenerator[Check | None]:
        yield await self.get()

        stream = self.create_saved_stream(
            Check.from_model,
        )

        async for saved in stream:
            yield saved

    @rpc.method
    async def get(self) -> Check | None:
        with suppress(DoesNotExistError):
            return Check.from_model(self.service.get())
        return None

    @rpc.method
    def start(self) -> Check:
        check = self.service.start()
        return Check.from_model(check)

    @rpc.method
    def move_to_initial(self) -> Check:
        check = self.service.move_to_initial()
        return Check.from_model(check)

    @rpc.method
    def measure(self) -> Check:
        check = self.service.measure()
        return Check.from_model(check)

    @rpc.method
    def adjust_position(self, *, position: Vec2) -> Check:
        check = self.service.adjust_position(position)
        return Check.from_model(check)

    @rpc.method
    def adjust_options(self, *, options: measurement.FiducialOptions) -> Check:
        check = self.service.adjust_options(options)
        return Check.from_model(check)

    @rpc.method
    def confirm_measured(self) -> Check:
        check = self.service.confirm_measured()
        return Check.from_model(check)

    @rpc.method
    def confirm_manual(self) -> Check:
        check = self.service.confirm_manual()
        return Check.from_model(check)

    @rpc.method
    def skip(self) -> Check:
        check = self.service.skip()
        return Check.from_model(check)


class Check(Schema, frozen=True):
    name: str
    board_name: str
    board_position: Vec2

    state: m.State
    initial_position: Vec2 | None
    position: Vec2 | None
    options: measurement.FiducialOptions
    result: measurement.rpc.XYResult | None
    is_optional: bool
    was_manual: bool

    is_done: bool
    outcome: Outcome

    @classmethod
    def from_model(cls, check: m.Check):
        return cls(
            name=check.fiducial.name,
            board_name=check.fiducial.board.name,
            board_position=check.fiducial.position,
            state=check.state,
            initial_position=check.initial_position,
            position=check.position,
            options=check.options,
            result=measurement.rpc.to_schema(check.result),
            is_optional=check.is_optional,
            was_manual=check.was_manual,
            is_done=check.is_done,
            outcome=check.outcome,
        )


Check.model_rebuild()
