# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Request dispatcher, which given a method and a request, invokes the request and creates a response.
"""

from collections.abc import Mapping
from contextvars import ContextVar
from dataclasses import dataclass

from glimmer.common.contextvars_ext import use_contextvar
from glimmer.common.jsonrpc import sansio

current_request: ContextVar[sansio.Request | None] = ContextVar("current_request", default=None)


@dataclass(kw_only=True, slots=True, repr=False)
class Dispatcher:
    routes: Mapping[str, sansio.Method]

    async def handle(self, request: str) -> str | None:
        response = await self.dispatch(request)

        if response is None:
            return None

        return sansio.dispatcher.encode_response(response)

    async def dispatch(self, request: sansio.Request | str) -> sansio.Response | None:
        match sansio.dispatcher.resolve_request(self.routes, request):
            case None:
                # Request is a notification, no response
                return None
            case sansio.Response() as response:
                # Request error
                return response
            case (request, method, bound):
                pass

        try:
            with use_contextvar(current_request, request):
                result = await method.invoke_async(bound)

        except Exception as err:  # noqa: BLE001
            result = err

        return sansio.dispatcher.create_response(request, result)
