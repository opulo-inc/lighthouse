# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Final, Literal

from glimmer.common.schema import Schema
from glimmer.dogfood2.common.rpc import RPCServerService, controller, method

from . import (
    boards,
    bottom_camera,
    feeders,
    fiducial,
    mechanical_home,
    primary_nozzle,
    review,
    secondary_nozzle,
    visual_home,
)
from . import model as m
from .service import Service


def register_controllers(
    rpc: RPCServerService,
    service: Service,
):
    rpc.register_controller(
        controller=PreflightRPC(
            create_service=lambda: service,
        ),
    )
    rpc.register_controller(
        controller=mechanical_home.rpc.MechanicalHomeRPC(
            create_service=service.mechanical_home,
        ),
    )
    rpc.register_controller(
        controller=visual_home.rpc.VisualHomeRPC(
            create_service=service.visual_home,
        ),
    )
    rpc.register_controller(
        controller=primary_nozzle.rpc.PrimaryNozzleRPC(
            create_service=service.primary_nozzle,
        ),
    )
    rpc.register_controller(
        controller=bottom_camera.rpc.BottomCameraRPC(
            create_service=service.bottom_camera,
        ),
    )
    rpc.register_controller(
        controller=secondary_nozzle.rpc.SecondaryNozzleRPC(
            create_service=service.secondary_nozzle,
        ),
    )
    rpc.register_controller(
        controller=feeders.rpc.FeedersRPC(
            create_service=service.feeders,
        ),
    )
    rpc.register_controller(
        controller=feeders.rpc.CurrentFeederRPC(
            create_service=service.feeders,
        ),
    )
    rpc.register_controller(
        controller=boards.rpc.BoardsRPC(
            create_service=service.boards,
        ),
    )
    rpc.register_controller(
        controller=boards.rpc.CurrentBoardRPC(
            create_service=service.boards,
        ),
    )
    rpc.register_controller(
        controller=fiducial.rpc.FiducialRPC(
            create_service=service.fiducial,
        ),
    )
    rpc.register_controller(
        controller=review.rpc.ReviewRPC(
            create_service=service.review,
        ),
    )


@controller(prefix="preflight")
@dataclass(kw_only=True, slots=True, frozen=True)
class PreflightRPC:
    create_service: Final[Callable[[], Service]]

    @property
    def service(self) -> Service:
        return self.create_service()

    @method
    def get(self) -> Preflight:
        preflight = self.service.repository.get()
        return Preflight.from_model(preflight)

    @method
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
