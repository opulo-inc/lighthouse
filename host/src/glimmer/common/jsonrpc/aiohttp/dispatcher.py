# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import inspect
from collections.abc import Mapping
from contextvars import ContextVar

from glimmer.common import logging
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

_log = logging.named("jsonrpc")


async def handle(routes: Routes, request: str) -> str:
    response = await dispatch(routes, request)
    return dispatcher.encode_response(response)


async def dispatch(
    routes: Routes,
    request: Request | str,
    *,
    transparent_exceptions: bool = False,
) -> Response:
    match dispatcher.resolve_request(routes, request):
        case ErrResponse() as response:
            return response
        case (request, method, bound):
            pass

    return await invoke(
        request,
        method,
        bound,
        transparent_exceptions=transparent_exceptions,
    )


async def invoke(
    request: Request,
    method: AsyncMethod,
    bound: inspect.BoundArguments,
    *,
    transparent_exceptions: bool = False,
) -> Response:
    try:
        with use_contextvar(current_request, request):
            _log.debug(f"invoking {method.name}")
            result = await method.invoke(bound)

    except Exception as err:
        if transparent_exceptions:
            raise
        _log.exception(f"error invoking {method.name}")
        result = err

    return create_response(request, result)
