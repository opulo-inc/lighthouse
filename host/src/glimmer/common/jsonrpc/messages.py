# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Basic implementation of JSON-RPC 2.0 message types

See:
-https://www.jsonrpc.org/specification
"""

import enum
from collections.abc import Mapping, Sequence
from typing import Generic, Self, final

import pydantic
from typing_extensions import TypeVar

type ValueType = Mapping[str, "ValueType"] | Sequence["ValueType"] | str | int | float | bool | None
type ArrayType = Sequence[ValueType]
type ObjectType = Mapping[str, "ValueType"]
type RequestParamsType = Sequence[ValueType] | ArrayType | ObjectType | None
type ResultType = pydantic.BaseModel | ArrayType | ObjectType | ValueType | None
type IDType = int | str | None
ValidationError = pydantic.ValidationError


@final
class Unset(pydantic.BaseModel):
    pass


unset = Unset()


class _Base(pydantic.BaseModel):
    @classmethod
    def decode(cls, data: str) -> Self:
        return cls.model_validate_json(data)

    def encode(self) -> str:
        exclude = set()
        for k in self.model_fields:
            if getattr(self, k) == unset:
                exclude.add(k)

        return self.model_dump_json(exclude_none=False, exclude=exclude)


class Request(_Base):
    jsonrpc: str = "2.0"
    method: str
    id: IDType = None
    params: pydantic.SerializeAsAny[RequestParamsType] = None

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
    def create_notification_with_model(cls, method: str, data: pydantic.BaseModel):
        """Helper for creating a notification with a pydantic model instance as the data.

        It's sugar for Request(method="method_name", params=[model.model_dump()])
        """
        return cls(method=method, params=[data.model_dump(mode="json", serialize_as_any=True)])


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


_ResultTypeT = TypeVar("_ResultTypeT", bound=ResultType)


class Response(_Base, Generic[_ResultTypeT]):
    jsonrpc: str = "2.0"
    id: IDType
    result: _ResultTypeT | Unset = unset
    error: Error | Unset = unset

    @property
    def is_error(self):
        return self.error != unset

    @pydantic.model_validator(mode="after")
    def validate_response(self):
        if self.jsonrpc != "2.0":
            msg = "jsonrpc field must be '2.0'"
            raise ValueError(msg)

        if self.result != unset and (self.id is None or self.id == ""):
            msg = "id must be a valid int or non-empty string"
            raise ValueError(msg)

        if self.error == unset and self.result == unset:
            msg = "result or error must be set"
            raise ValueError(msg)

        if self.error != unset and self.result != unset:  # noqa: PLR1714
            msg = f"result can not be present if error is set, error is {self.error!r}"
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
            msg = f"{details[0]}"
            return cls.create_parse_error(message=msg, data=details)

        msg = f"{err.error_count()} validation errors for {err.title}"
        return cls.create_invalid_request(id=None, message=msg, data=details)
