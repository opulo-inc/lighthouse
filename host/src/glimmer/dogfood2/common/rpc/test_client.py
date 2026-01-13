# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import itertools
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Final, overload

from glimmer.common.jsonrpc.messages import Notification, Request, Response
from glimmer.common.jsonrpc.types import ParameterValues

from .service import Service


@dataclass(repr=False, slots=True)
class TestClient:
    service: Final[Service]
    notifications: list[Notification] = field(
        default_factory=list,
    )
    id_: Iterator[int] = field(
        default_factory=lambda: itertools.count(0),
    )

    def __post_init__(self):
        self.service.on_notify.add_listener(self._handle_notification)

    def _handle_notification(self, notification: Notification):
        self.notifications.append(notification)

    def call_with_response(self, method: str, params: ParameterValues | None = None) -> Response | None:
        return self.service.thread.run_in_loop(
            self.service.jsonrpc.router.dispatch(
                Request(
                    id=next(self.id_),
                    method=method,
                    params=params,
                )
            )
        )

    @overload
    def call(self, method: str, params: ParameterValues | None = None, /) -> None: ...
    @overload
    def call[T](self, type_: type[T], method: str, params: ParameterValues | None = None, /) -> T: ...

    def call(
        self,
        type_or_method: type | str,
        method_or_params: str | ParameterValues | None = None,
        params_or_unset: ParameterValues | None = None,
        /,
    ):
        match (type_or_method, method_or_params, params_or_unset):
            case (type() as type_, str() as method, params):
                pass
            case (str() as method, params, None):
                type_ = None
                pass
            case _:
                raise TypeError()

        response = self.call_with_response(method=method, params=params)
        assert response is not None, f"expected response from {method}"

        assert not response.is_error, f"unexpected error from {method}: {response.error}"

        if type_ is not None:
            assert isinstance(response.result, type_), (
                f"unexpected result type from {method}: expected {type_.__name__}, got {type(response.result).__name__}"
            )

        return response.result
