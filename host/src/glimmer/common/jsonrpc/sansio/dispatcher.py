# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Mapping
from inspect import BoundArguments

from glimmer.common import logging

from .errors import EncodeError, MethodNotFoundError, RPCError
from .messages import Error, ErrResponse, Request, Response, create_err_response
from .method import Method
from .types import ErrorCode

_log = logging.named("jsonrpc")


def resolve_request[M: Method = Method](
    routes: Mapping[str, M], request: str | Request
) -> ErrResponse | tuple[Request, M, BoundArguments]:
    match parse_request(request):
        case ErrResponse() as response:
            _log.error(f"unparsable request: {response.error.message}")
            return response
        case Request() as request:
            pass

    match resolve_method(routes, request):
        case ErrResponse() as response:
            _log.error(f"unresolvable request to {request.method}: {response.error.message}")
            return response
        case _ as method:
            pass

    match bind_method(method, request):
        case ErrResponse() as response:
            _log.error(f"invalid request to {request.method}: {response.error.message}")
            return response
        case _ as bound:
            pass

    return request, method, bound


def parse_request(request: str | Request) -> Request | ErrResponse:
    match request:
        case Request():
            return request
        case str() as encoded:
            try:
                return Request.decode(encoded)
            except RPCError as err:
                return create_err_response(err)

    return ErrResponse(
        id=None,
        error=Error(
            code=ErrorCode.INTERNAL_ERROR,
            message=f"Unexpected type passed to parse_request, got {type(request)!r} expected str or Request",
        ),
    )


def resolve_method[M: Method = Method](routes: Mapping[str, M], request: Request) -> M | ErrResponse:
    method = routes.get(request.method)

    if method is None:
        return create_err_response(
            MethodNotFoundError(
                method=request.method,
            ),
            request.id,
        )

    return method


def bind_method(method: Method, request: Request) -> BoundArguments | ErrResponse:
    try:
        bound = method.bind(request.params)
    except RPCError as err:
        return create_err_response(err, request.id)

    return bound


def encode_response(response: Response) -> str:
    try:
        return response.encode()
    except EncodeError as err:
        _log.error(f"unencodable response: {err!r}")
        return create_err_response(err, response.id).encode()
