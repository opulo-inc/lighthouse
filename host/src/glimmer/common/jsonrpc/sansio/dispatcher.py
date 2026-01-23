# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Mapping
from inspect import BoundArguments

from .errors import EncodeError, MethodNotFoundError, RPCError
from .messages import Request, Response
from .method import Method, MethodFnReturn
from .types import ErrorCode


def resolve_request[M: Method = Method](
    routes: Mapping[str, M], request: str | Request
) -> Response | tuple[Request, M, BoundArguments] | None:
    match parse_request(request):
        case Response() as response:
            return response
        case Request() as request if request.is_notification:
            return None
        case Request() as request:
            pass

    match resolve_method(routes, request):
        case Response() as response:
            return response
        case _ as method:
            pass

    match bind_method(method, request):
        case Response() as response:
            return response
        case _ as bound:
            pass

    return request, method, bound


def parse_request(request: str | Request) -> Request | Response:
    match request:
        case Request():
            return request
        case str() as encoded:
            try:
                return Request.decode(encoded)
            except RPCError as err:
                return Response.create(request=None, result=err)

    return Response.create_error(
        id=None,
        code=ErrorCode.INTERNAL_ERROR,
        message=f"Unexpected type passed to parse_request, got {type(request)!r}",
    )


def resolve_method[M: Method = Method](routes: Mapping[str, M], request: Request) -> M | Response:
    method = routes.get(request.method)

    if method is None:
        return Response.create(
            request=request,
            result=MethodNotFoundError(
                method=request.method,
            ),
        )

    return method


def bind_method(method: Method, request: Request) -> Response | BoundArguments:
    try:
        bound = method.bind(request.params)
    except RPCError as err:
        return Response.create(
            request=request,
            result=err,
        )

    return bound


def create_response(request: Request, result_or_err: MethodFnReturn | Exception) -> Response:
    return Response.create(
        request=request,
        result=result_or_err,
    )


def encode_response(response: Response) -> str:
    try:
        return response.encode()
    except EncodeError as err:
        return Response.create_error(
            id=response.id,
            code=err.code,
            message=err.message,
            data=err.data,
        ).encode()
