# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pydantic
import pytest
from pydantic import ValidationError

from .errors import (
    EncodeError,
    InvalidParametersError,
    MethodNotFoundError,
    ParseError,
    RequestError,
    RPCError,
)
from .messages import Error, Notification, Request, Response, unset
from .types import ErrorCode


def test_request():
    req = Request(method="thing")

    assert req.jsonrpc == "2.0"
    assert req.method == "thing"
    assert req.id is None
    assert req.params is None
    assert req.is_notification

    # Integer ID
    req = Request(method="thing", id=1234)
    assert req.id == 1234
    assert not req.is_notification

    # String ID
    req = Request(method="thing", id="1234")
    assert req.id == "1234"
    assert not req.is_notification

    # Positional parameters
    req = Request(method="thing", params=[1, 2, 3])
    assert req.params == [1, 2, 3]

    # Named parameters
    req = Request(method="thing", params=dict(a=1, b=2))
    assert req.params == dict(a=1, b=2)

    # Invalid JSON-RPC field
    with pytest.raises(ValidationError, match="jsonrpc field must be"):
        _ = Request(jsonrpc="234", method="thing")


def test_request_decode():
    # Regular request, no params
    req = Request.decode('{"jsonrpc":"2.0","id":123,"method":"hello"}')
    assert req.id == 123
    assert req.method == "hello"
    assert req.params is None
    assert not req.is_notification

    # String id
    req = Request.decode('{"jsonrpc":"2.0","id":"123","method":"hello"}')
    assert req.id == "123"

    # Positional parameters
    req = Request.decode('{"jsonrpc":"2.0","id":123,"method":"hello","params":["a",1,null]}')
    assert req.params == ["a", 1, None]

    # Named parameters
    req = Request.decode('{"jsonrpc":"2.0","id":123,"method":"hello","params":{"a":1,"2":"two","three":null}}')
    assert req.params == {"a": 1, "2": "two", "three": None}

    # Single dict as positional parameter
    req = Request.decode('{"jsonrpc":"2.0","id":123,"method":"hello","params":[{"a":1}]}')
    assert req.params == [{"a": 1}]

    # Notification
    req = Request.decode('{"jsonrpc":"2.0","method":"hello"}')
    assert req.is_notification

    # Invalid json
    with pytest.raises(ParseError):
        _ = Request.decode('{"jsonrpc...')

    # Invalid JSON-RPC field
    with pytest.raises(InvalidParametersError, match="jsonrpc field must be"):
        _ = Request.decode('{"jsonrpc":"1","id":123,"method":"hello"}')


def test_notification():
    # With plain types as params
    notif = Notification.create("notification", (1, 2))
    assert notif.params == (1, 2)
    assert notif.encode() == '{"jsonrpc":"2.0","method":"notification","params":[1,2]}'

    notif = Notification.create("notification", dict(a=1))
    assert notif.params == dict(a=1)
    assert notif.encode() == '{"jsonrpc":"2.0","method":"notification","params":{"a":1}}'

    # With model as params
    class NotificationData(pydantic.BaseModel, frozen=True):
        a: int

    notif = Notification.create("notification", NotificationData(a=1))
    assert notif.params == (NotificationData(a=1),)

    assert notif.encode() == '{"jsonrpc":"2.0","method":"notification","params":[{"a":1}]}'


def test_response():
    # Remember: "None" is a valid response, it defaults to a special "Unset"
    # value.
    resp = Response(id=123, result=None)
    assert resp.id == 123
    assert resp.result is None
    assert resp.error == unset

    # With string ID
    resp = Response(id="123", result=None)
    assert resp.id == "123"

    # Invalid JSON-RPC field
    with pytest.raises(ValidationError, match="jsonrpc field must be"):
        _ = Response(jsonrpc="234", id=None)

    # Result set, but no ID set.
    with pytest.raises(ValidationError, match="id must be a valid"):
        _ = Response(id=None, result=None)

    # Neither result or error set
    with pytest.raises(ValidationError, match="result or error"):
        _ = Response(id=123)

    # Both result and error set
    with pytest.raises(ValidationError, match="error is set"):
        _ = Response(id=123, result=None, error=Error(code=0))


def test_response_encode():
    resp = Response(id=123, result=None)
    assert resp.encode() == '{"jsonrpc":"2.0","id":123,"result":null}'
    resp = Response(id=123, result=456)
    assert resp.encode() == '{"jsonrpc":"2.0","id":123,"result":456}'
    resp = Response(id=123, result="abc")
    assert resp.encode() == '{"jsonrpc":"2.0","id":123,"result":"abc"}'
    resp = Response(id=123, result=[1, 2, 3])
    assert resp.encode() == '{"jsonrpc":"2.0","id":123,"result":[1,2,3]}'
    resp = Response(id=123, result=dict(a=1, b=2, c=3))
    assert resp.encode() == '{"jsonrpc":"2.0","id":123,"result":{"a":1,"b":2,"c":3}}'
    resp = Response(id=None, error=Error(code=-5))
    assert resp.encode() == '{"jsonrpc":"2.0","id":null,"error":{"code":-5,"message":null,"data":null}}'
    resp = Response(id=123, error=Error(code=-5, message="oops", data="abc"))
    assert resp.encode() == '{"jsonrpc":"2.0","id":123,"error":{"code":-5,"message":"oops","data":"abc"}}'


def test_response_encode_invalid():
    with pytest.raises(EncodeError):
        Response(id=123, result=ValueError("uh oh")).encode()


def test_response_create():
    # Already a response, should set the id and return.
    req = Request(method="hello", id=42)
    assert Response.create(request=req, result=Response(id=0, result="world")) == Response(id=42, result="world")

    result = Response.create(request=None, result=ParseError(reason="oops"))
    assert result is not None
    assert isinstance(result.error, Error)
    assert result.error.code == ErrorCode.PARSE_ERROR

    result = Response.create(request=req, result=RequestError("oops"))
    assert result is not None
    assert isinstance(result.error, Error)
    assert result.error.code == ErrorCode.INVALID_REQUEST

    result = Response.create(request=req, result=InvalidParametersError(reason="oops"))
    assert result is not None
    assert isinstance(result.error, Error)
    assert result.error.code == ErrorCode.INVALID_PARAMS

    result = Response.create(request=req, result=MethodNotFoundError(method="hello"))
    assert result is not None
    assert isinstance(result.error, Error)
    assert result.error.code == ErrorCode.METHOD_NOT_FOUND

    # User errors
    result = Response.create(request=req, result=RPCError(msg="oops"))
    assert result is not None
    assert isinstance(result.error, Error)
    assert result.error.code == ErrorCode.INTERNAL_ERROR

    # Unexpected errors
    result = Response.create(request=req, result=RuntimeError("oops"))
    assert result is not None
    assert isinstance(result.error, Error)
    assert result.error.code == ErrorCode.INTERNAL_ERROR

    # Regular data
    result = Response.create(request=req, result=dict(hello="world"))
    assert result is not None
    assert result.result == dict(hello="world")
