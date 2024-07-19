# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Request router used to implement JSON-RPC servers.

It functionally serves the same role as a WebApplication's Router: it matches
a request to one of a set of named methods, invokes the method, and returns
the result as a Response ready to send to the client.
"""

from collections.abc import Callable
from contextvars import ContextVar
from types import MappingProxyType
from typing import Any

import pydantic

from ._method import Method, MethodFnType, MethodValidationError
from .group import group_methods, group_name
from .messages import ErrorCodes, ErrorDataType, Request, Response, ResultType

current_request: ContextVar[Request | None] = ContextVar("current_request", default=None)

type _RegisterDecoratorType[T] = Callable[[T], T]


class Router:
    def __init__(self):
        super().__init__()
        self._methods: dict[str, Method] = {}

    def register[T: MethodFnType](self, name: str | None = None) -> _RegisterDecoratorType[T]:
        def _register(fn: T) -> T:
            nonlocal name
            if name is None:
                name = fn.__name__
            self._methods[name] = Method(fn, name=name)
            return fn

        return _register

    def register_function(self, fn: MethodFnType, name: str | None = None) -> None:
        if name is None:
            name = fn.__name__

        self._methods[name] = Method(fn, name=name)

    def register_group(self, group: Any) -> None:
        prefix = group_name(group)

        for method_name, method_fn in group_methods(group):
            full_name = f"{prefix}.{method_name}"
            self.register_function(method_fn, name=full_name)

    @property
    def methods(self) -> MappingProxyType[str, Method]:
        return MappingProxyType(self._methods)

    async def dispatch(self, req: Request) -> Response | None:
        method = self._methods.get(req.method)

        if method is None:
            return _make_response(req, Response.create_method_not_found(req))

        try:
            bound = method.validate(req.params)
        except MethodValidationError as err:
            return _make_response(req, err)

        current_request_token = current_request.set(req)

        try:
            result = await method.call(bound)

        except Exception as err:  # noqa: BLE001
            return _make_response(req, err)

        finally:
            current_request.reset(current_request_token)

        return _make_response(req, result)


class RPCError(Exception):
    """Generic exception that can be raised by RPC methods to indicate an error with additional details."""

    def __init__(self, msg: str, *, code: int = ErrorCodes.INTERNAL_ERROR, data: ErrorDataType = None) -> None:
        super().__init__(msg)
        self.message = msg
        self.code = code
        self.data = data


def abort(
    msg,
    *,
    code: int = ErrorCodes.INTERNAL_ERROR,
    data: ErrorDataType = None,
    **kwargs,
):
    """Helper for raising an RPCError, similar to Flask.abort."""
    __tracebackhide__ = True

    if data is not None and kwargs:
        msg = "abort() takes either a data argument or keyword arguments, not both"
        raise TypeError(msg)

    if data is None and kwargs:
        data = kwargs

    raise RPCError(msg, code=code, data=data)


def _make_response(req: Request, result: ResultType | Response | BaseException) -> Response | None:
    if req.is_notification:
        return None

    response = None

    match result:
        case TypeError():
            response = Response.create_invalid_params(
                req,
                f"{result}",
            )
        case MethodValidationError():
            if result.__cause__:
                result = result.__cause__
            response = Response.create_invalid_params(req, f"{result}")
        case RPCError():
            response = Response.create_error(
                id=req.id,
                code=result.code,
                message=result.message,
                data=result.data,
            )
        case BaseException():
            response = Response.create_internal_error(
                req,
                f"{type(result).__name__}: {result}",
            )
        case Response():
            response = result
            response.id = req.id
        case pydantic.BaseModel():
            response = Response(
                id=req.id,
                result=result,
            )
        case _:
            response = Response(
                id=req.id,
                result=result,
            )

    return response
