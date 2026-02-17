# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import inspect
from collections.abc import Mapping
from contextvars import ContextVar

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

type Routes = Mapping[str, AsyncMethod]


async def handle(routes: Routes, request: str) -> str:
    response = await dispatch(routes, request)
    return dispatcher.encode_response(response)


async def dispatch(routes: Routes, request: Request | str) -> Response:
    match dispatcher.resolve_request(routes, request):
        case ErrResponse() as response:
            return response
        case (request, method, bound):
            pass

    return await invoke(request, method, bound)


async def invoke(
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
