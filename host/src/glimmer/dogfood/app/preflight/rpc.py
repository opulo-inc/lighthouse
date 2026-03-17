# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Sequence
from contextlib import suppress
from dataclasses import dataclass
from typing import Final, Literal

from glimmer.common.event_stream import stream
from glimmer.common.schema import Schema
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.datastore import DoesNotExistError, SavedEvent

from . import (
    boards,
    bottom_camera,
    feeders,
    mechanical_home,
    primary_nozzle,
    review,
    secondary_nozzle,
    visual_home,
)
from . import check as c_m
from . import model as m
from .service import Service


def create_controllers(
    *,
    create_service: Callable[[], Service],
):
    yield Controller(
        create_service=create_service,
    )
    yield mechanical_home.rpc.Controller(
        create_service=lambda: create_service().mechanical_home,
    )
    yield visual_home.rpc.Controller(
        create_service=lambda: create_service().visual_home,
    )
    yield primary_nozzle.rpc.Controller(
        create_service=lambda: create_service().primary_nozzle,
    )
    yield bottom_camera.rpc.Controller(
        create_service=lambda: create_service().bottom_camera,
    )
    yield secondary_nozzle.rpc.Controller(
        create_service=lambda: create_service().secondary_nozzle,
    )
    yield from feeders.rpc.create_controllers(
        create_service=lambda: create_service().feeders,
    )
    yield from boards.rpc.create_controllers(
        create_service=lambda: create_service().boards,
    )
    yield review.rpc.Controller(
        create_service=lambda: create_service().review,
    )


@rpc.controller(prefix="preflight")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    create_service: Final[Callable[[], Service]]

    @property
    def service(self) -> Service:
        return self.create_service()

    @rpc.notifier
    async def changed(self):
        yield await self.get()

        def transformer(event: SavedEvent):
            if not isinstance(event.value, m.Preflight):
                return None
            return Preflight.from_model(event.value)

        with stream(self.service.store.on_saved, transformer=transformer) as events:
            async for saved in events:
                if saved is not None:
                    yield saved

    @rpc.method
    async def get(self) -> Preflight | None:
        with suppress(DoesNotExistError):
            return Preflight.from_model(self.service.get())

    @rpc.method
    def cancel(self) -> None:
        self.service.cancel()


class Preflight(Schema, frozen=True):
    current_step: str | None
    steps: Sequence[Step]
    outcome: m.Outcome
    is_cancelled: bool
    is_completed: bool
    is_done: bool

    @classmethod
    def from_model(cls, model: m.Preflight):
        current_step = model.current_step

        return cls(
            current_step=current_step.NAME if current_step is not None else None,
            steps=[
                Step.from_model(
                    model=step,
                    is_current=step is current_step,
                )
                for step in model.steps
            ],
            outcome=model.outcome,
            is_cancelled=model.is_cancelled,
            is_completed=model.is_completed,
            is_done=model.is_done,
        )


class Step(Schema, frozen=True):
    name: str
    state: Literal["in_progress"] | c_m.Outcome

    @classmethod
    def from_model(cls, model: m.Step, *, is_current: bool):
        if is_current:
            state = "in_progress"
        else:
            state = model.outcome

        return cls.model_construct(
            name=model.NAME,
            state=state,
        )


Preflight.model_rebuild()
Step.model_rebuild()
