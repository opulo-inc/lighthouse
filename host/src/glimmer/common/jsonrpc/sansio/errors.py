# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pydantic
import pydantic_core

from .types import ErrorCode, ErrorData

#
# Configuration/setup errors
#


class InvalidMethodError(TypeError):
    """Errors related to creating and binding methods"""


class ConflictingParameterBindingError(InvalidMethodError):
    def __init__(self, *, name: str) -> None:
        super().__init__(f"Method {name!r} can not have both positional and named parameters")


class MissingParameterAnnotationError(InvalidMethodError):
    def __init__(self, *, function_name, parameter_name) -> None:
        super().__init__(f"Missing type annotation for parameter {parameter_name!r} of method {function_name!r}")


class InvalidValidationModelError(InvalidMethodError):
    def __init__(self, *, fn, message: str) -> None:
        super().__init__(f"Unable to create valid Pydantic model for {fn!r}: {message}")


#
# Runtime errors
#


class RPCError(Exception):
    """Base class for all errors that can be raised during dispatch."""

    CODE = ErrorCode.INTERNAL_ERROR

    def __init__(self, msg: str, *, code: int | None = None, data: ErrorData = None) -> None:
        super().__init__(msg)
        self.message = msg
        self.code = code if code is not None else self.CODE
        self.data = data


class EncodeError(RPCError):
    def __init__(self, *, reason: str, cause: pydantic_core.PydanticSerializationError) -> None:
        super().__init__(f"Could not encode message: {reason}")
        self.__cause__ = cause


class InvalidSyncInvocationError(RPCError):
    def __init__(self, *, fn: str):
        super().__init__(f"Can not invoke async function {fn} synchronously")


class RequestError(RPCError):
    """Errors related to request processing."""

    CODE = ErrorCode.INVALID_REQUEST


class ParseError(RequestError):
    CODE = ErrorCode.PARSE_ERROR

    def __init__(self, *, reason: str) -> None:
        super().__init__(f"Could not parse request: {reason}")


class MethodNotFoundError(RequestError):
    CODE = ErrorCode.METHOD_NOT_FOUND

    def __init__(self, *, method: str) -> None:
        super().__init__(f"Method {method} not found")


class InvalidParametersError(RequestError):
    CODE = ErrorCode.INVALID_PARAMS

    def __init__(self, *, reason: str, cause: pydantic.ValidationError | None = None) -> None:
        super().__init__(
            f"Invalid request: {reason}",
            data=self._summarize_validation_errors(cause),
        )
        self.__cause__ = cause

    def _summarize_validation_errors(
        self,
        err: pydantic.ValidationError | None = None,
    ) -> None | dict:
        if err is None:
            return None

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

        return dict(summary=msg, details=details)


class InvalidParameterStructureError(RequestError):
    CODE = ErrorCode.INVALID_PARAMS

    def __init__(self, *, method: str, expected: str, actual: str):
        super().__init__(f"Parameter values for {method} should be an {expected}, got {actual!r}")


class InvalidParameterNameError(RequestError):
    CODE = ErrorCode.INVALID_PARAMS

    def __init__(self, *, method: str, message: str):
        super().__init__(f"Invalid parameter names for {method}: {message}")


class InvalidParameterValueError(RequestError):
    CODE = ErrorCode.INVALID_PARAMS

    def __init__(self, *, method: str, message: str):
        super().__init__(f"Invalid parameter values for {method}: {message}")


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

    raise RPCError(msg, code=code, data=data)
