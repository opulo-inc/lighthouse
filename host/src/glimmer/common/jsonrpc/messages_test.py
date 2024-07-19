# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pydantic
import pytest

from . import Error, ErrorCodes, Request, Response, ValidationError, unset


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

    # Invalid JSON-RPC field
    with pytest.raises(ValidationError, match="jsonrpc field must be"):
        _ = Request.decode('{"jsonrpc":"1","id":123,"method":"hello"}')


def test_create_notification_with_model():
    class NotificationData(pydantic.BaseModel):
        a: int

    req = Request.create_notification_with_model("notification", NotificationData(a=1))
    assert req.params == [dict(a=1)]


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


def test_response_from_validation_error():
    validation_err = None
    try:
        _ = Request(jsonrpc="abc", method="hello")
    except ValidationError as err:
        validation_err = err

    assert validation_err is not None

    resp = Response.from_validation_error(validation_err)

    assert resp.id is None
    assert resp.result == unset
    assert isinstance(resp.error, Error)
    assert resp.error.code == ErrorCodes.INVALID_REQUEST
    assert resp.error.message is not None
    assert "1 validation errors" in resp.error.message
    assert isinstance(resp.error.data, list)
    assert len(resp.error.data) == 1


def test_response_from_parse_error():
    validation_err = None
    try:
        _ = Request.decode("<{!@#}")
    except ValidationError as err:
        validation_err = err

    assert validation_err is not None

    resp = Response.from_validation_error(validation_err)

    assert resp.id is None
    assert resp.result == unset
    assert isinstance(resp.error, Error)
    assert resp.error.code == ErrorCodes.PARSE_ERROR
    assert resp.error.message is not None
    assert "Invalid JSON" in resp.error.message
    assert isinstance(resp.error.data, list)
    assert len(resp.error.data) == 1
