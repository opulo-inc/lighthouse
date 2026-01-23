# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Basic implementation of JSON-RPC 2.0 message types

See:
-https://www.jsonrpc.org/specification
"""

from __future__ import annotations

from typing import Self, final

import pydantic
from pydantic_core import PydanticSerializationError

from glimmer.common.dataclasses_ext import DataclassInstance

from .errors import (
    EncodeError,
    InvalidParametersError,
    ParseError,
    RequestError,
    RPCError,
)
from .types import ErrorCode, ErrorData, ParameterValues, RequestID, Result


@final
class Unset(pydantic.BaseModel):  # pyright: ignore[reportUninitializedInstanceVariable]
    pass


unset = Unset()


class _Base(pydantic.BaseModel):
    @classmethod
    def decode(cls, data: str) -> Self:
        try:
            return cls.model_validate_json(data)
        except pydantic.ValidationError as err:
            # Is this a JSON parse error?
            is_parse_error = any(error["type"] == "json_invalid" for error in err.errors())
            if is_parse_error:
                raise ParseError(reason=f"{err}") from err
            # Otherwise this is an invalid request (e.g., JSON parsed but one of the validators failed)
            raise InvalidParametersError(reason=f"{err}", cause=err) from err

    def encode(self) -> str:
        exclude = set()
        for k in self.__class__.model_fields:
            if getattr(self, k) == unset:
                exclude.add(k)

        try:
            return self.model_dump_json(exclude_none=False, exclude=exclude, warnings="error")
        except PydanticSerializationError as err:
            raise EncodeError(reason=f"{err}", cause=err) from err


class Request(_Base):
    jsonrpc: str = "2.0"
    method: str
    id: RequestID = None
    params: ParameterValues = None

    @property
    def is_notification(self):
        return self.id is None

    @pydantic.model_validator(mode="after")
    def validate_request(self):
        if self.jsonrpc != "2.0":
            msg = "jsonrpc field must be '2.0'"
            raise ValueError(msg)
        return self


class Notification(_Base):
    jsonrpc: str = "2.0"
    method: str
    params: pydantic.SerializeAsAny[ParameterValues]

    @classmethod
    def create(
        cls, method: str, params: pydantic.BaseModel | DataclassInstance | ParameterValues | None
    ) -> Notification:
        match params:
            case (pydantic.BaseModel() | DataclassInstance()) as model:
                params = (model,)
            case _:
                pass

        return cls(
            method=method,
            params=params,
        )

    @property
    def is_notification(self):
        return True


class Error(_Base):
    code: int
    message: str | None = None
    data: pydantic.SerializeAsAny[ErrorData] = None


class Response(_Base):
    jsonrpc: str = "2.0"
    id: RequestID
    result: pydantic.SerializeAsAny[Result | Unset] = unset
    error: Error | Unset = unset

    @property
    def is_error(self):
        return self.error != unset

    def raise_for_error(self) -> None:
        error = self.error
        if isinstance(error, Unset):
            return

        raise RequestError(
            code=error.code,
            msg=error.message or "",
            data=error.data,
        )

    def result_as[T](self, type_: type[T]) -> T:
        if self.is_error:
            msg = f"response is an error: {self.error!r}"
            raise ValueError(msg)

        if self.result is unset:
            msg = "response has no result"
            raise ValueError(msg)

        if not isinstance(self.result, type_):
            msg = f"response result is not of expected type {type_!r}, got {type(self.result)!r}"
            raise TypeError(msg)

        return self.result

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
    def create(cls, *, request: Request | None, result: Result | Response | BaseException) -> Response:
        if request and request.is_notification:
            msg = "cannot create Response for notification Request"
            raise ValueError(msg)

        match result:
            # It's already a response, so just set the ID.
            case Response() as response:
                response.id = request.id if request else None
                return response

            case RPCError() as err:
                return cls.create_error(
                    id=request.id if request else None,
                    code=err.code,
                    message=err.message,
                    data=err.data,
                )

            case Exception() as err:
                return cls.create_error(
                    id=request.id if request else None,
                    code=ErrorCode.INTERNAL_ERROR,
                    message=f"{type(err).__name__}: {err}",
                )

            case _:
                pass

        if request is None:
            msg = "request must be provided for non-error results"
            raise ValueError(msg)

        match result:
            # Pydantic model / dataclasses
            case (pydantic.BaseModel() | DataclassInstance()) as model:
                return cls(
                    id=request.id,
                    result=model,
                )

            # Everything else
            case _:
                return cls(
                    id=request.id,
                    result=result,
                )

    @classmethod
    def create_error(
        cls,
        *,
        id: int | str | None,
        code: int,
        message: str = "",
        data: ErrorData = None,
    ) -> Response:
        return Response(
            id=id,
            error=Error(code=code, message=message, data=data),
        )
