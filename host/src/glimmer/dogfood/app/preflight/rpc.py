# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Final, Literal

from glimmer.common.schema import Schema
from glimmer.dogfood.common import rpc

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
from . import model as m
from .repository import Repository
from .service import Service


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
        if (preflight := repository.optional()) is None:
            return
        rpc.notify(
            "preflight",
            [Preflight.from_model(preflight)],
        )

    repository.add_listener(handle_changed)

    mechanical_home.rpc.setup(
        rpc=rpc,
        repository=repository.mechanical_home,
        create_service=lambda: create_service().mechanical_home,
    )
    visual_home.rpc.setup(
        rpc=rpc,
        repository=repository.visual_home,
        create_service=lambda: create_service().visual_home,
    )
    primary_nozzle.rpc.setup(
        rpc=rpc,
        repository=repository.primary_nozzle,
        create_service=lambda: create_service().primary_nozzle,
    )
    bottom_camera.rpc.setup(
        rpc=rpc,
        repository=repository.bottom_camera,
        create_service=lambda: create_service().bottom_camera,
    )
    secondary_nozzle.rpc.setup(
        rpc=rpc,
        repository=repository.secondary_nozzle,
        create_service=lambda: create_service().secondary_nozzle,
    )
    feeders.rpc.setup(
        rpc=rpc,
        repository=repository.feeders,
        create_service=lambda: create_service().feeders,
    )
    boards.rpc.setup(
        rpc=rpc,
        repository=repository.boards,
        create_service=lambda: create_service().boards,
    )
    review.rpc.setup(
        rpc=rpc,
        repository=repository.review,
        create_service=lambda: create_service().review,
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
        preflight = self.service.preflight.optional()
        if preflight is None:
            return None
        return Preflight.from_model(preflight)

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
