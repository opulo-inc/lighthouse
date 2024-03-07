# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Request router used to implement JSON-RPC servers.

It functionally serves the same role as a WebApplication's Router: it matches
a request to one of a set of named methods, invokes the method, and returns
the result as a Response ready to send to the client.
"""

from collections.abc import Awaitable, Callable
from contextvars import ContextVar

from .messages import Error, ErrorCodes, Request, Response, ResultType

type MethodType = Callable[..., Awaitable[Response | ResultType]]


current_request: ContextVar[Request | None] = ContextVar("current_request", default=None)


class Router:
    def __init__(self):
        super().__init__()
        self._methods: dict[str, MethodType] = {}

    def register(self, name: str, method: MethodType):
        self._methods[name] = method

    async def dispatch(self, req: Request) -> Response | None:
        def maybe_respond(resp):
            if req.is_notification:
                return None
            resp.id = req.id
            return resp

        method = self._methods.get(req.method)

        if method is None:
            return maybe_respond(
                Response(
                    id=req.id,
                    error=Error(
                        code=ErrorCodes.METHOD_NOT_FOUND,
                        message=f"method {req.method} not found",
                    ),
                )
            )

        args = []
        kwargs = {}

        if isinstance(req.params, list):
            args = req.params
        elif isinstance(req.params, dict):
            kwargs = req.params
        elif req.params is not None:
            return maybe_respond(
                Response.create_invalid_params(
                    req,
                    f"params must be array or object, got {type(req.params)}",
                )
            )

        result = None

        current_request_token = current_request.set(req)

        try:
            result = await method(*args, **kwargs)

        except TypeError as err:
            return maybe_respond(
                Response.create_invalid_params(
                    req,
                    f"{err!s}",
                )
            )
        except Exception as err:  # noqa: BLE001
            return maybe_respond(
                Response.create_internal_error(
                    req,
                    f"{type(err)}: {err!s}",
                )
            )

        finally:
            current_request.reset(current_request_token)

        if isinstance(result, Response):
            return maybe_respond(result)

        return maybe_respond(
            Response(
                id=req.id or -1,
                result=result,
            )
        )
