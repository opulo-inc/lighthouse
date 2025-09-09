# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pydantic
import pydantic_core

from .types import ErrorCode, ErrorData


class BaseJSONRPCError(Exception):
    pass


class JSONRPCError(BaseJSONRPCError):
    """Generic exception that can be raised by user-implemented RPC methods to indicate an error with additional details.

    See also: `abort()` in `router`.
    """

    def __init__(self, msg: str, *, code: int = ErrorCode.INTERNAL_ERROR, data: ErrorData = None) -> None:
        super().__init__(msg)
        self.message = msg
        self.code = code
        self.data = data


class InvalidMethodError(BaseJSONRPCError):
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


class RequestError(BaseJSONRPCError):
    """Errors related to request processing and dispatch."""


class ParseError(RequestError):
    def __init__(self, *, reason: str, cause: pydantic.ValidationError | None = None) -> None:
        super().__init__(f"Could not parse request: {reason}")
        self.__cause__ = cause


class InvalidRequestError(RequestError):
    def __init__(self, *, reason: str, cause: pydantic.ValidationError | None = None) -> None:
        super().__init__(f"Invalid request: {reason}")
        self.__cause__ = cause


class MethodNotFoundError(RequestError):
    def __init__(self, *, method: str) -> None:
        super().__init__(f"Method {method} not found")


class InvalidParametersError(RequestError):
    """Errors related to parameter values"""


class InvalidParametersStructureError(InvalidParametersError):
    def __init__(self, *, fn: str, expected: str, actual: str):
        super().__init__(f"Parameter values for {fn} should be an {expected}, got {actual!r}")


class InvalidParameterNameError(InvalidParametersError):
    def __init__(self, *, fn: str, message: str):
        super().__init__(f"Invalid parameter values for {fn}: {message}")


class InvalidParameterValueError(InvalidParametersError):
    def __init__(self, *, fn: str, message: str):
        super().__init__(f"Invalid parameter values for {fn}: {message}")


class InvalidSyncInvocationError(InvalidMethodError):
    def __init__(self, *, fn: str):
        super().__init__(f"Can not invoke async function {fn} synchronously")


class EncodeError(BaseJSONRPCError):
    def __init__(self, *, reason: str, cause: pydantic_core.PydanticSerializationError) -> None:
        super().__init__(f"Could not encode message: {reason}")
        self.__cause__ = cause
