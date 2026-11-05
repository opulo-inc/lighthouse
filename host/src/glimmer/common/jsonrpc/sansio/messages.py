# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Message types used for RPC requests, responses, and notifications.

These are modified versions of the usual JSON-RPC 2.0 messages, mostly simplifying for our use case:

- We do not use the `jsonrpc` field.
- Requests do not require an ID, simplifying the case of using basic HTTP since correlation of responses to requests is
  handled by the transport layer (HTTP request/response correlation).
- Request parameters are always passed by name, simplifying parameter parsing and validation.
- Error data must be a JSON object or null, never an array, simplifying error handling and validation.
- Instead of Notifications being a type of Request, Notifications are completely distinct, eliminating the
  need for dealing with requests that might be notifications in our routing logic.
- Responses and Notifications include a millisecond timestamp field (`ts`).
- There are no batches.

See:
- JSON-RPC Specification: https://www.jsonrpc.org/specification

"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Self

import pydantic
from pydantic_core import PydanticSerializationError

from glimmer.common.time_ext import time_ms

from .errors import (
    EncodeError,
    InvalidParametersError,
    ParseError,
    RequestError,
    RPCError,
)
from .types import ErrorCode, ErrorData, MessageID, ParameterValues, Result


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
        try:
            return self.model_dump_json(exclude_none=False, warnings="error")
        except PydanticSerializationError as err:
            raise EncodeError(reason=f"{err}", cause=err) from err


class Request(_Base):
    id: MessageID | None = None
    method: str
    params: ParameterValues = None


class Notification(_Base):
    name: str
    ts: int = pydantic.Field(default_factory=time_ms)
    value: pydantic.SerializeAsAny[Result] = None

    def prepare(self) -> PreparedNotification:
        encoded = self.encode()
        return PreparedNotification(original=self, encoded=encoded)


@dataclass(kw_only=True, slots=True, frozen=True)
class PreparedNotification:
    original: Notification
    encoded: str


class Error(_Base):
    code: int
    message: str | None = None
    data: pydantic.SerializeAsAny[ErrorData] = None


class OkResponse(_Base):
    id: MessageID
    ts: int = pydantic.Field(default_factory=time_ms)
    result: pydantic.SerializeAsAny[Result]

    def result_as[T](self, type_: type[T]) -> T:
        if not isinstance(self.result, type_):
            msg = f"response result is not of expected type {type_!r}, got {type(self.result)!r}"
            raise TypeError(msg)
        return self.result

    def decode_result[T](self, type_: type[T], *, extra: pydantic.config.ExtraValues = "ignore") -> T:
        if isinstance(self.result, type_):
            return self.result

        adapter = pydantic.TypeAdapter(type_)
        return adapter.validate_python(self.result, extra=extra)


class ErrResponse(_Base):
    id: MessageID | None
    ts: int = pydantic.Field(default_factory=time_ms)
    error: Error

    def as_exception(self):
        return RequestError(
            code=self.error.code,
            msg=self.error.message or "",
            data=self.error.data,
        )


type Response = OkResponse | ErrResponse


def create_err_response(result: Exception, id: MessageID | None = None) -> ErrResponse:
    match result:
        case RPCError() as err:
            return ErrResponse(
                id=id,
                error=Error(
                    code=err.code,
                    message=err.message,
                    data=err.data,
                ),
            )

        case Exception() as err:
            return ErrResponse(
                id=id,
                error=Error(
                    code=ErrorCode.INTERNAL_ERROR,
                    message=f"{type(err).__name__}: {err}",
                ),
            )


def create_response(request: Request | None, result: Result | Response | Exception) -> Response:
    request_id = request.id if request else None

    match result:
        # If already a response, just ensure the ID is set correctly (if request is provided) and return it
        case (OkResponse() | ErrResponse()) as response:
            if request_id is not None:
                response.id = request_id
            return response

        case Exception() as err:
            return create_err_response(err, request_id)

        case _:
            pass

    if request is None:
        msg = "request must be provided for non-error results"
        raise ValueError(msg)

    return OkResponse(
        id=request_id if request_id is not None else time_ms(),
        result=result,
    )


def decode_response(data: str) -> Response:
    adapter = pydantic.TypeAdapter(OkResponse | ErrResponse)
    return adapter.validate_json(data)


def result_as[T](response: Response, type_: type[T]) -> T:
    match response:
        case ErrResponse(error=error):
            msg = f"response is an error {error.code}: {error.message!r}"
            raise ValueError(msg) from response.as_exception()
        case OkResponse():
            return response.result_as(type_)
