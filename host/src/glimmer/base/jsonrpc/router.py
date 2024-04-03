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
from typing import Any

import pydantic

from .messages import Request, Response, ResultType
from .method import Method, MethodFnType, MethodValidationError
from .service import service_methods, service_name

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

    def register_instance(self, inst: Any) -> None:
        svc_name = service_name(inst)

        for method_name, method_fn in service_methods(inst):
            full_name = f"{svc_name}.{method_name}"
            self.register_function(method_fn, name=full_name)

    def methods(self):
        return self._methods.keys()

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


def _make_response(req: Request, result: ResultType | Response | BaseException) -> Response | None:
    if req.is_notification:
        return None

    match result:
        case TypeError():
            result = Response.create_invalid_params(
                req,
                f"{result}",
            )
        case MethodValidationError():
            if result.__cause__:
                result = result.__cause__
            result = Response.create_invalid_params(req, f"{result}")
        case BaseException():
            result = Response.create_internal_error(
                req,
                f"{type(result)}: {result}",
            )
        case Response():
            result.id = req.id
        case pydantic.BaseModel():
            result = Response[type(result)](
                id=req.id,
                result=result,
            )
        case _:
            result = Response(
                id=req.id,
                result=result,
            )

    return result
