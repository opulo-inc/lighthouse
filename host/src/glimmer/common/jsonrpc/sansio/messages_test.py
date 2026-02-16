# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pydantic
import pytest

from .errors import (
    EncodeError,
    InvalidParametersError,
    MethodNotFoundError,
    ParseError,
    RequestError,
    RPCError,
)
from .messages import Error, ErrResponse, Notification, OkResponse, Request, create_response
from .types import ErrorCode


def test_request():
    req = Request(method="thing")

    assert req.method == "thing"
    assert req.id is None
    assert req.params is None

    # Integer ID
    req = Request(method="thing", id=1234)
    assert req.id == 1234

    # String ID
    req = Request(method="thing", id="1234")
    assert req.id == "1234"

    # Parameters
    req = Request(method="thing", params=dict(a=1, b=2))
    assert req.params == dict(a=1, b=2)


def test_request_decode():
    # Regular request, no params
    req = Request.decode('{"id":123,"method":"hello"}')
    assert req.id == 123
    assert req.method == "hello"
    assert req.params is None

    # String id
    req = Request.decode('{"id":"123","method":"hello"}')
    assert req.id == "123"

    # Named parameters
    req = Request.decode('{"id":123,"method":"hello","params":{"a":1,"2":"two","three":null}}')
    assert req.params == {"a": 1, "2": "two", "three": None}

    # Invalid json
    with pytest.raises(ParseError):
        _ = Request.decode('{"jsonrpc...')


def test_notification():
    # With no value
    notif = Notification(name="notification", ts=1)
    assert notif.name == "notification"
    assert notif.value is None
    assert notif.encode() == '{"name":"notification","ts":1,"value":null}'

    # With plain types as value
    notif = Notification(name="notification", value=(1, 2), ts=1)
    assert notif.value == (1, 2)
    assert notif.encode() == '{"name":"notification","ts":1,"value":[1,2]}'

    notif = Notification(name="notification", value=dict(a=1), ts=1)
    assert notif.value == dict(a=1)
    assert notif.encode() == '{"name":"notification","ts":1,"value":{"a":1}}'

    # With model as value
    class NotificationData(pydantic.BaseModel, frozen=True):
        a: int

    notif = Notification(name="notification", value=NotificationData(a=1), ts=1)
    assert notif.value == NotificationData(a=1)

    assert notif.encode() == '{"name":"notification","ts":1,"value":{"a":1}}'


def test_ok_response():
    # Explicit null result
    resp = OkResponse(id=123, result=None)
    assert resp.id == 123
    assert resp.result is None
    assert resp.ts is not None

    # With string ID
    resp = OkResponse(id="123", result=None)
    assert resp.id == "123"


def test_response_encode():
    resp = OkResponse(id=123, result=None, ts=1)
    assert resp.encode() == '{"id":123,"ts":1,"result":null}'
    resp = OkResponse(id=123, result=456, ts=1)
    assert resp.encode() == '{"id":123,"ts":1,"result":456}'
    resp = OkResponse(id=123, result="abc", ts=1)
    assert resp.encode() == '{"id":123,"ts":1,"result":"abc"}'
    resp = OkResponse(id=123, result=[1, 2, 3], ts=1)
    assert resp.encode() == '{"id":123,"ts":1,"result":[1,2,3]}'
    resp = OkResponse(id=123, result=dict(a=1, b=2, c=3), ts=1)
    assert resp.encode() == '{"id":123,"ts":1,"result":{"a":1,"b":2,"c":3}}'
    resp = ErrResponse(id=None, error=Error(code=-5), ts=1)
    assert resp.encode() == '{"id":null,"ts":1,"error":{"code":-5,"message":null,"data":null}}'
    resp = ErrResponse(id=123, error=Error(code=-5, message="oops", data=dict(a="abc")), ts=1)
    assert resp.encode() == '{"id":123,"ts":1,"error":{"code":-5,"message":"oops","data":{"a":"abc"}}}'


def test_response_encode_invalid():
    with pytest.raises(EncodeError):
        OkResponse(id=123, result=ValueError("uh oh")).encode()


def test_create_response():
    req = Request(method="hello", id=42)

    # Already a response, should set the id and return.
    assert create_response(request=req, result=OkResponse(id=0, result="world")) == OkResponse(id=42, result="world")

    # Test error results
    result = create_response(request=None, result=ParseError(reason="oops"))
    assert isinstance(result, ErrResponse)
    assert result.error.code == ErrorCode.PARSE_ERROR

    result = create_response(request=req, result=RequestError("oops"))
    assert isinstance(result, ErrResponse)
    assert result.error.code == ErrorCode.INVALID_REQUEST

    result = create_response(request=req, result=InvalidParametersError(reason="oops"))
    assert isinstance(result, ErrResponse)
    assert result.error.code == ErrorCode.INVALID_PARAMS

    result = create_response(request=req, result=MethodNotFoundError(method="hello"))
    assert result is not None
    assert isinstance(result, ErrResponse)
    assert result.error.code == ErrorCode.METHOD_NOT_FOUND

    # User errors
    result = create_response(request=req, result=RPCError(msg="oops"))
    assert isinstance(result, ErrResponse)
    assert result.error.code == ErrorCode.INTERNAL_ERROR

    # Unexpected errors
    result = create_response(request=req, result=RuntimeError("oops"))
    assert isinstance(result, ErrResponse)
    assert result.error.code == ErrorCode.INTERNAL_ERROR

    # Regular data
    result = create_response(request=req, result=dict(hello="world"))
    assert isinstance(result, OkResponse)
    assert result.result == dict(hello="world")
