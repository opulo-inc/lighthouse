# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.common.schema import Schema
from glimmer.dogfood2.app.preflight.check import Outcome
from glimmer.dogfood2.common.rpc import Service as RPCService
from glimmer.dogfood2.common.rpc import controller, method

from . import model as m
from .service import Repository, Service


def setup(
    *,
    rpc: RPCService,
    repository: Repository,
    create_service: Callable[[], Service],
):
    rpc.register_controller(
        controller=Controller(
            create_service=create_service,
        ),
    )

    def handle_changed():
        rpc.notify(
            "preflight.primary_nozzle",
            dict(
                primary_nozzle=Check.from_model(repository.get()),
            ),
        )

    repository.add_listener(handle_changed)


@controller(prefix="preflight.primary_nozzle")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    create_service: Final[Callable[[], Service]]

    @property
    def service(self) -> Service:
        return self.create_service()

    @method
    def get(self) -> Check:
        check = self.service.check.get()
        return Check.from_model(check)

    @method
    def start(self) -> None:
        self.service.start()

    @method
    def move_to_reference(self) -> None:
        self.service.move_to_reference()

    @method
    def adjust_position(self, *, position: Vec3) -> None:
        self.service.adjust_position(position)

    @method
    def confirm(self) -> None:
        self.service.confirm()

    @method
    def skip(self) -> None:
        self.service.skip()


class Check(Schema, frozen=True):
    state: m.State
    name: str
    reference_position: Vec3
    initial_offset: Vec3
    position: Vec3
    initial_position: Vec3
    offset: Vec3
    is_done: bool
    outcome: Outcome

    @classmethod
    def from_model(cls, check: m.Check):
        return cls(
            state=check.state,
            name=check.name,
            reference_position=check.reference_position,
            initial_offset=check.initial_offset,
            initial_position=check.initial_position,
            position=check.position,
            offset=check.offset,
            is_done=check.is_done,
            outcome=check.outcome,
        )


Check.model_rebuild()
