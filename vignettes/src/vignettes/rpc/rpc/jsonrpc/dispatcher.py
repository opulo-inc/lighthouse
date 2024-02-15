# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
"""

from collections.abc import Awaitable, Callable

from .messages import Error, ErrorCodes, Request, Response, ValueType

type MethodType = Callable[..., Awaitable[Response | ValueType]]


class Dispatcher:
    def __init__(self):
        self._methods: dict[str, MethodType] = {}

    def register(self, name: str, method: MethodType):
        self._methods[name] = method

    async def dispatch(self, req: Request) -> Response | None:
        def maybe(resp):
            return resp if not req.is_notification else None

        method = self._methods.get(req.method)

        if method is None:
            return maybe(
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
            return maybe(
                Response.create_invalid_params(
                    req,
                    f"params must be array or object, got {type(req.params)}",
                )
            )

        try:
            result = await method(*args, **kwargs)

        except TypeError as err:
            return maybe(
                Response.create_invalid_params(
                    req,
                    f"invalid parameters: {err!s}",
                )
            )
        except Exception as err:  # noqa: BLE001
            maybe(
                Response.create_internal_error(
                    req,
                    f"internal error: {err!s}",
                )
            )

        if isinstance(result, Response):
            return maybe(result)

        return maybe(
            Response(
                id=req.id,
                result=result,
            )
        )
