# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.dogfood2.common.rpc import controller, method

from . import rpc_schema as s
from .repository import Repository


@controller(prefix="preflight")
@dataclass(kw_only=True, slots=True, frozen=True)
class PreflightRPC:
    repository: Final[Repository]

    @method
    def get(self) -> s.Preflight:
        preflight = self.repository.get()
        return s.Preflight.from_model(preflight)

    @method
    def cancel(self) -> None:
        preflight = self.repository.get()
        preflight.cancel()
        self.repository.save()
