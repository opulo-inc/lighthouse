# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Basic implementation of JSON-RPC 2.0

See:
-https://www.jsonrpc.org/specification
"""

import enum
from collections.abc import Awaitable, Callable

import pydantic

type ValueType = dict[str, "ValueType"] | list["ValueType"] | str | int | float | bool | None
type ArrayType = list[ValueType]
type ObjectType = dict[str, "ValueType"]
type IDType = int | str | None


class _Base(pydantic.BaseModel):
    @classmethod
    def decode(cls, data: str):
        return cls.model_validate_json(data)

    def encode(self):
        return self.model_dump_json()


class Request(_Base):
    jsonrpc: str = "2.0"
    method: str
    id: IDType = None
    params: ArrayType | ObjectType | None = None

    @property
    def is_notification(self):
        return self.id is None

    @pydantic.model_validator(mode="after")
    def validate_request(self):
        if self.jsonrpc != "2.0":
            msg = "jsonrpc field must be '2.0'"
            raise ValueError(msg)
        return self

    @classmethod
    def decode(cls, data: str):
        try:
            return super().decode(data)
        except pydantic.ValidationError as err:
            return Response.from_validation_error(err)


class ErrorCodes(enum.IntEnum):
    PARSE_ERROR = -32700
    INVALID_REQUEST = -32600
    METHOD_NOT_FOUND = -32601
    INVALID_PARAMS = -32602
    INTERNAL_ERROR = -32603


class Error(_Base):
    code: int
    message: str | None = None
    data: ValueType | None = None


class Response(_Base):
    jsonrpc: str = "2.0"
    id: IDType
    result: ValueType | None = None
    error: Error | None = None

    @pydantic.model_validator(mode="after")
    def validate_response(self):
        if self.jsonrpc != "2.0":
            msg = "jsonrpc field must be '2.0'"
            raise ValueError(msg)

        if self.result is not None and (self.id is None or self.id == ""):
            msg = "id must be a valid int or non-empty string"
            raise ValueError(msg)

        if not ((self.result is not None) ^ (self.error is not None)):
            msg = "must have either result or error"
            raise ValueError(msg)

        return self

    @classmethod
    def create_error(
        cls,
        *,
        id: int | str | None,  # noqa: A002
        code: int,
        message: str = "",
        data: ValueType = None,
    ):
        return Response(
            id=id,
            error=Error(code=code, message=message, data=data),
        )

    @classmethod
    def create_parse_error(
        cls,
        message: str = "",
        data: ValueType = None,
    ):
        return cls.create_error(
            id=None,
            code=ErrorCodes.PARSE_ERROR,
            message=message,
            data=data,
        )

    @classmethod
    def create_invalid_request(
        cls,
        id: IDType,  # noqa: A002
        message: str = "",
        data: ValueType = None,
    ):
        return cls.create_error(
            id=id,
            code=ErrorCodes.INVALID_REQUEST,
            message=message,
            data=data,
        )

    @classmethod
    def create_method_not_found(
        cls,
        req: Request,
    ):
        return cls.create_error(
            id=req.id,
            code=ErrorCodes.METHOD_NOT_FOUND,
            message=f"method {req.method} not found",
        )

    @classmethod
    def create_invalid_params(
        cls,
        req: Request,
        message: str = "invalid method parameters",
    ):
        return cls.create_error(
            id=req.id,
            code=ErrorCodes.INVALID_PARAMS,
            message=message,
        )

    @classmethod
    def create_internal_error(
        cls,
        req: Request,
        message: str = "internal server error",
    ):
        return cls.create_error(
            id=req.id,
            code=ErrorCodes.INTERNAL_ERROR,
            message=message,
        )

    @classmethod
    def from_validation_error(cls, err: pydantic.ValidationError):
        details = []
        is_parse_error = False

        for line in err.errors():
            msg = line["msg"]

            if line["type"] == "json_invalid":
                is_parse_error = True

            if line["loc"]:
                msg = ".".join(str(x) for x in line["loc"]) + ": " + msg

            details.append(msg)

        if is_parse_error:
            return cls.create_parse_error(message=err.title, data=details)

        return cls.create_invalid_request(id=None, message=err.title, data=details)


type RPCMethodType = Callable[..., Awaitable[Response | ValueType]]


class Dispatcher:
    def __init__(self):
        self._methods: dict[str, RPCMethodType] = {}

    def register(self, name: str, method: RPCMethodType):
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


if __name__ == "__main__":
    from rich import print

    r = Request(method="hello", id=1, params=[1, 2, 3])
    print(r)
    r_json = r.encode()
    print(r_json)
    r_roundtrip = r.decode(r_json)
    print(r_roundtrip)

    r = Response(
        id=2,
        result="result",
    )
    print(r)
    r_json = r.encode()
    print(r_json)
    r_roundtrip = r.decode(r_json)
    print(r_roundtrip)

    r = Response(
        id=3,
        error=Error(
            code=ErrorCodes.INVALID_REQUEST,
            message="message",
            data={"a": 1},
        ),
    )
    print(r)
    r_json = r.encode()
    print(r_json)
    r_roundtrip = r.decode(r_json)
    print(r_roundtrip)
