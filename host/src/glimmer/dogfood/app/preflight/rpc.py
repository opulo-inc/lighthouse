# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Sequence
from contextlib import suppress
from dataclasses import dataclass
from typing import Final, Literal

from glimmer.common.events import Emitter, Event
from glimmer.common.schema import Schema
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store import NotFoundError

from . import (
    boards,
    bottom_camera,
    check,
    feeders,
    mechanical_home,
    primary_nozzle,
    review,
    secondary_nozzle,
    visual_home,
)
from . import model as m
from .service import Service
from .store import SavedEvent


def setup(
    *,
    rpc: rpc.Registrar,
    create_service: Callable[[], Service],
    on_preflight_saved: Event[SavedEvent],
):
    rpc.register(
        controller=Controller(
            create_service=create_service,
        ),
    )

    on_any_check_saved: Emitter[check.CheckSavedEvent] = Emitter()

    def handle_saved(event: SavedEvent):
        rpc.notify(
            "preflight",
            [Preflight.from_model(event.preflight)],
        )
        if event.check is not None:
            on_any_check_saved.fire(
                check.CheckSavedEvent(
                    check=event.check,
                )
            )

    on_preflight_saved(handle_saved)

    mechanical_home.rpc.setup(
        rpc=rpc,
        create_service=lambda: create_service().mechanical_home,
        on_check_saved=on_any_check_saved.add_listener,
    )
    visual_home.rpc.setup(
        rpc=rpc,
        create_service=lambda: create_service().visual_home,
        on_check_saved=on_any_check_saved.add_listener,
    )
    primary_nozzle.rpc.setup(
        rpc=rpc,
        create_service=lambda: create_service().primary_nozzle,
        on_check_saved=on_any_check_saved.add_listener,
    )
    bottom_camera.rpc.setup(
        rpc=rpc,
        create_service=lambda: create_service().bottom_camera,
        on_check_saved=on_any_check_saved.add_listener,
    )
    secondary_nozzle.rpc.setup(
        rpc=rpc,
        create_service=lambda: create_service().secondary_nozzle,
        on_check_saved=on_any_check_saved.add_listener,
    )
    feeders.rpc.setup(
        rpc=rpc,
        create_service=lambda: create_service().feeders,
        on_check_saved=on_any_check_saved.add_listener,
    )
    boards.rpc.setup(
        rpc=rpc,
        create_service=lambda: create_service().boards,
        on_check_saved=on_any_check_saved.add_listener,
    )
    review.rpc.setup(
        rpc=rpc,
        create_service=lambda: create_service().review,
        on_check_saved=on_any_check_saved.add_listener,
    )


@rpc.controller(prefix="preflight")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    create_service: Final[Callable[[], Service]]

    @property
    def service(self) -> Service:
        return self.create_service()

    @rpc.method
    async def get(self) -> Preflight | None:
        with suppress(NotFoundError):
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
    state: Literal["not_started", "in_progress", "skipped", "completed"]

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
