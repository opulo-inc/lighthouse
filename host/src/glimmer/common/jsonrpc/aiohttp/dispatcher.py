# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Request dispatcher, which given a method and a request, invokes the request and creates a response.
"""

import inspect
from collections.abc import Mapping
from contextvars import ContextVar
from dataclasses import dataclass

from glimmer.common.contextvars_ext import use_contextvar
from glimmer.common.jsonrpc.sansio import (
    AsyncMethod,
    ErrResponse,
    Request,
    Response,
    create_response,
    dispatcher,
)

current_request: ContextVar[Request | None] = ContextVar("current_request", default=None)


@dataclass(kw_only=True, slots=True, repr=False)
class Dispatcher:
    routes: Mapping[str, AsyncMethod]

    async def handle(self, request: str) -> str | None:
        response = await self.dispatch(request)
        return dispatcher.encode_response(response)

    async def dispatch(self, request: Request | str) -> Response:
        match dispatcher.resolve_request(self.routes, request):
            case ErrResponse() as response:
                return response
            case (request, method, bound):
                pass

        return await self.invoke(request, method, bound)

    async def invoke(
        self,
        request: Request,
        method: AsyncMethod,
        bound: inspect.BoundArguments,
    ) -> Response:
        try:
            with use_contextvar(current_request, request):
                result = await method.invoke(bound)

        except Exception as err:  # noqa: BLE001
            result = err

        return create_response(request, result)
