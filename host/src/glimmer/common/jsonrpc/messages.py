# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Basic implementation of JSON-RPC 2.0 message types

See:
-https://www.jsonrpc.org/specification
"""

from __future__ import annotations

from types import EllipsisType
from typing import Self, final

import pydantic
from pydantic_core import PydanticSerializationError

from glimmer.common.dataclasses_ext import DataclassInstance

from .errors import (
    EncodeError,
    InvalidParametersError,
    InvalidRequestError,
    JSONRPCError,
    MethodNotFoundError,
    ParseError,
)
from .types import ErrorCode, ErrorData, ParameterValues, RequestID, Result


@final
class Unset(pydantic.BaseModel):  # pyright: ignore[reportUninitializedInstanceVariable]
    pass


unset = Unset()


class _Base(pydantic.BaseModel):
    @classmethod
    def decode(cls, data: str) -> Self | ParseError | InvalidRequestError:
        try:
            return cls.model_validate_json(data)
        except pydantic.ValidationError as err:
            # Is this a JSON parse error?
            is_parse_error = any(error["type"] == "json_invalid" for error in err.errors())
            if is_parse_error:
                return ParseError(reason=f"{err}", cause=err)
            # Otherwise this is an invalid request (e.g., JSON parsed but one of the validators failed)
            return InvalidRequestError(reason=f"{err}", cause=err)

    @classmethod
    def decode_or_raise(cls, data: str) -> Self:
        result = cls.decode(data)
        if isinstance(result, Exception):
            raise result
        return result

    def encode(self) -> str | EncodeError:
        exclude = set()
        for k in self.__class__.model_fields:
            if getattr(self, k) == unset:
                exclude.add(k)

        try:
            return self.model_dump_json(exclude_none=False, exclude=exclude, warnings="error")
        except PydanticSerializationError as err:
            return EncodeError(reason=f"{err}", cause=err)

    def encode_or_raise(self) -> str:
        result = self.encode()
        if isinstance(result, Exception):
            raise result
        return result


class Request(_Base):
    jsonrpc: str = "2.0"
    method: str
    id: RequestID = None
    params: ParameterValues = None

    @classmethod
    def create(cls, req: str | Request) -> Request | Response:
        if isinstance(req, Request):
            return req

        match cls.decode(req):
            case Request() as req:
                return req
            case ParseError() as err:
                return Response.create_from_parse_error(err=err)
            case InvalidRequestError() as err:
                return Response.create_from_invalid_request_error(err=err)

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

        raise JSONRPCError(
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
    def create(cls, *, req: Request | Notification, result: Result | Response | BaseException) -> Response | None:
        if req.is_notification or isinstance(req, Notification):
            return None

        match result:
            # It's already a response, so just set the ID.
            case Response() as response:
                response.id = req.id
                return response

            # Request errors
            case ParseError() as err:
                return cls.create_from_parse_error(err=err)

            case InvalidRequestError() as err:
                return cls.create_from_invalid_request_error(err=err)

            case MethodNotFoundError():
                return cls.create_method_not_found(req=req)

            case InvalidParametersError() as err:
                return cls.create_from_invalid_parameters_error(req=req, err=err)

            # User-thrown errors
            case JSONRPCError() as err:
                return cls.create_from_jsonrpc_error(req=req, err=err)

            # Unexpected errors
            case Exception() as err:
                return cls.create_from_unknown_exception(req=req, err=err)

            # Pydantic model / dataclasses
            case (pydantic.BaseModel() | DataclassInstance()) as model:
                return cls(
                    id=req.id,
                    result=model,
                )

            # Everything else
            case _:
                return cls(
                    id=req.id,
                    result=result,
                )

    #
    # Slightly lower-level constructors
    #

    @classmethod
    def create_from_parse_error(cls, *, err: ParseError) -> Response:
        return cls.create_parse_error(message=f"{err!r}")

    @classmethod
    def create_from_invalid_request_error(cls, *, err: InvalidRequestError) -> Response:
        if isinstance(err.__cause__, pydantic.ValidationError):
            msg, details = cls._summarize_validation_error(err=err.__cause__)
        else:
            msg, details = f"{err!r}", None

        return cls.create_invalid_request(message=msg, data=details)

    @classmethod
    def create_from_invalid_parameters_error(cls, *, req: Request, err: InvalidParametersError) -> Response:
        if isinstance(err.__cause__, pydantic.ValidationError):
            msg, details = cls._summarize_validation_error(err=err.__cause__)
        else:
            msg, details = f"{err!r}", None

        return cls.create_invalid_params(req=req, message=msg, data=details)

    @classmethod
    def create_from_jsonrpc_error(cls, *, req: Request, err: JSONRPCError) -> Response:
        return cls.create_error(
            id=req.id,
            code=err.code,
            message=err.message,
            data=err.data,
        )

    @classmethod
    def create_from_unknown_exception(cls, *, req: Request, err: Exception) -> Response:
        # TODO: Use loglady.exception_capture here.
        return cls.create_internal_error(
            req=req,
            message=f"{type(err).__name__}: {err}",
        )

    @classmethod
    def _summarize_validation_error(
        cls,
        *,
        err: pydantic.ValidationError,
    ):
        # TODO: This currently creates some pretty messy responses. If this becomes an issue, it might make sense to
        # do a better job of summarizing these validation errors.
        details = []
        is_parse_error = False

        for line in err.errors():
            msg = line["msg"]

            if line["loc"]:
                msg = ".".join(str(x) for x in line["loc"]) + ": " + msg

            details.append(msg)

        if is_parse_error:
            msg = f"{details[0]}"

        msg = f"{err.error_count()} validation errors for {err.title}"

        return msg, details

    #
    # Lower-level constructors
    #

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

    @classmethod
    def create_parse_error(
        cls,
        *,
        message: str = "",
        data: ErrorData = None,
    ) -> Response:
        return cls.create_error(
            id=None,
            code=ErrorCode.PARSE_ERROR,
            message=message,
            data=data,
        )

    @classmethod
    def create_invalid_request(
        cls,
        *,
        message: str = "",
        data: ErrorData = None,
    ) -> Response:
        return cls.create_error(
            id=None,
            code=ErrorCode.INVALID_REQUEST,
            message=message,
            data=data,
        )

    @classmethod
    def create_method_not_found(
        cls,
        *,
        req: Request,
        message: str | EllipsisType = ...,
        data: ErrorData = None,
    ) -> Response | None:
        return cls.create_error(
            id=req.id,
            code=ErrorCode.METHOD_NOT_FOUND,
            message=message if message is not ... else f"method {req.method} not found",
            data=data,
        )

    @classmethod
    def create_invalid_params(
        cls,
        *,
        req: Request,
        message: str = "invalid method parameters",
        data: ErrorData = None,
    ) -> Response:
        return cls.create_error(
            id=req.id,
            code=ErrorCode.INVALID_PARAMS,
            message=message,
            data=data,
        )

    @classmethod
    def create_internal_error(
        cls,
        *,
        req: Request,
        message: str = "internal server error",
        data: ErrorData = None,
    ) -> Response:
        return cls.create_error(
            id=req.id,
            code=ErrorCode.INTERNAL_ERROR,
            message=message,
            data=data,
        )
