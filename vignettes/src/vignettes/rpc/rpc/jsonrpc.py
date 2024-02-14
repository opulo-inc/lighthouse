# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Basic implementation of JSON-RPC 2.0

See:
-https://www.jsonrpc.org/specification
"""

import enum

import pydantic

type ValueType = dict[str, "ValueType"] | list["ValueType"] | str | int | float | bool | None
type ArrayType = list[ValueType]
type ObjectType = dict[str, "ValueType"]


class _Base(pydantic.BaseModel):
    @classmethod
    def decode(cls, data: str):
        return cls.model_validate_json(data)

    def encode(self):
        return self.model_dump_json()


class Request(_Base):
    jsonrpc: str = "2.0"
    method: str
    id: str | int | None = None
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


class Error(_Base):
    code: int
    message: str | None = None
    data: ValueType | None = None


class Response(_Base):
    jsonrpc: str = "2.0"
    id: str | int | None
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


class ErrorCodes(enum.IntEnum):
    PARSE_ERROR = -32700
    INVALID_REQUEST = -32600
    METHOD_NOT_FOUND = -32601
    INVALID_PARAMS = -32602
    INTERNAL_ERROR = -32603


def validationerror_to_response(err: pydantic.ValidationError):
    code = ErrorCodes.INVALID_REQUEST

    details = []

    for line in err.errors():
        msg = line["msg"]

        if line["type"] == "json_invalid":
            code = ErrorCodes.PARSE_ERROR

        if line["loc"]:
            msg = ".".join(str(x) for x in line["loc"]) + ": " + msg

        details.append(msg)

    return Response(
        id=None,
        error=Error(code=code, message=err.title, data=details),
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
