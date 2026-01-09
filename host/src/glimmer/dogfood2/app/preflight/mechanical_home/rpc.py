# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.dogfood2.common.rpc import controller, method

from . import rpc_schema as s
from .service import Service


@controller(prefix="preflight.mechanical_home")
@dataclass(kw_only=True, slots=True, frozen=True)
class MechanicalHomeRPC:
    create_service: Final[Callable[[], Service]]

    @property
    def service(self) -> Service:
        return self.create_service()

    @method
    def get(self) -> s.Check:
        check = self.service.repository.get()
        return s.Check.from_model(check)

    @method
    def start(self) -> None:
        self.service.start()

    @method
    def prepare(self) -> None:
        self.service.prepare()

    @method
    def home(self) -> None:
        self.service.home()

    @method
    def confirm(self) -> None:
        self.service.skip()
