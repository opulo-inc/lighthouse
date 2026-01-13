# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final, override

from glimmer.common import jsonrpc
from glimmer.common.events import Emitter

from .routing import register_controller
from .service import Registrar


@dataclass(kw_only=True, slots=True)
class TestService(Registrar):
    """A minimal RPC service implementation useful for tests that don't need a full server."""

    on_notify: Emitter[jsonrpc.Notification] = field(init=False, default_factory=Emitter)

    router: Final[jsonrpc.Router] = field(
        default_factory=jsonrpc.Router,
    )

    @override
    def register(self, controller: object):
        register_controller(controller=controller, router=self.router)

    @override
    def notify(self, method: str, params: jsonrpc.ParameterValues) -> bool:
        notification = jsonrpc.Notification(
            method=method,
            params=params,
        )

        self.on_notify.fire(notification)
        return True
