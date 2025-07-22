# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Request router used to implement JSON-RPC servers.

It functionally serves the same role as a WebApplication's Router: it matches a request to one of a set of named
methods, invokes the method, and returns the result as a Response ready to send to the client.
"""

from collections.abc import Callable
from contextvars import Context, ContextVar, copy_context
from dataclasses import dataclass, field
from inspect import BoundArguments
from types import MappingProxyType

from .errors import InvalidParametersError, JSONRPCError, MethodNotFoundError
from .messages import ErrorCode, ErrorData, Request, Response
from .method import Method, MethodFn

current_request: ContextVar[Request | None] = ContextVar("current_request", default=None)

type _RegisterDecorator[T] = Callable[[T], T]


@dataclass(kw_only=True, slots=True)
class Router:
    context: Context = field(default_factory=copy_context, repr=False)

    _methods: dict[str, Method] = field(default_factory=dict, init=False, repr=False)

    def register[T: MethodFn](self, name: str | None = None) -> _RegisterDecorator[T]:
        def _register(fn: T) -> T:
            nonlocal name
            if name is None:
                name = fn.__name__
            self._methods[name] = Method.create(fn, name=name)
            return fn

        return _register

    def register_function(self, fn: MethodFn, name: str | None = None) -> None:
        if name is None:
            name = fn.__name__

        self.register_method(Method.create(fn, name=name))

    def register_method(self, method: Method) -> None:
        self._methods[method.name] = method

    @property
    def methods(self) -> MappingProxyType[str, Method]:
        return MappingProxyType(self._methods)

    @property
    def method_schemas(self) -> dict[str, dict]:
        return {k: v.schema() for k, v in self._methods.items()}

    async def dispatch(self, req: Request | str) -> Response | None:
        req_ = Request.create(req)

        # There was an error parsing the request.
        if isinstance(req_, Response):
            return req_

        # Lookup the method
        method = self._methods.get(req_.method)

        if method is None:
            return Response.create(req=req_, result=MethodNotFoundError(method=req_.method))

        try:
            bound = method.bind(req_.params)
        except InvalidParametersError as err:
            return Response.create(req=req_, result=err)

        context = self.context.copy()

        try:
            result = await context.run(self._dispatch, req=req_, method=method, bound=bound)

        except Exception as err:  # noqa: BLE001
            return Response.create(req=req_, result=err)

        else:
            return Response.create(req=req_, result=result)

    async def _dispatch(self, *, req: Request, method: Method, bound: BoundArguments):
        current_request.set(req)
        return await method.invoke_async(bound)


def abort(
    msg,
    *,
    code: int = ErrorCode.INTERNAL_ERROR,
    data: ErrorData = None,
    **kwargs,
):
    """Helper for raising an RPCError, similar to Flask.abort."""
    __tracebackhide__ = True

    if data is not None and kwargs:
        msg = "abort() takes either a data argument or keyword arguments, not both"
        raise TypeError(msg)

    if data is None and kwargs:
        data = kwargs

    raise JSONRPCError(msg, code=code, data=data)
