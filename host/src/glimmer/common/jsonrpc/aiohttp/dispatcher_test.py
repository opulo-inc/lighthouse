# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pydantic
import pytest

from glimmer.common.jsonrpc import AsyncMethod, Error, ErrorCode, Request, Response, unset

from . import Dispatcher, current_request


class ExampleModel(pydantic.BaseModel):
    field: str


def create_routes() -> dict[str, AsyncMethod]:
    routes = {}

    async def nullary():
        return None

    routes["nullary"] = AsyncMethod.create(fn=nullary)

    async def returns_list():
        return [1, 2, 3]

    routes["returns_list"] = AsyncMethod.create(fn=returns_list)

    async def returns_dict():
        return dict(a=1, b="2")

    routes["returns_dict"] = AsyncMethod.create(fn=returns_dict)

    async def returns_response():
        return Response(id=0, result="cool!")

    routes["returns_response"] = AsyncMethod.create(fn=returns_response)

    async def returns_model():
        return ExampleModel(field="hello!")

    routes["returns_model"] = AsyncMethod.create(fn=returns_model)

    async def hello_positional(name: str, /):
        return f"hello, {name}"

    routes["hello_positional"] = AsyncMethod.create(fn=hello_positional)

    async def hello_named(*, name: str):
        return f"hello, {name}"

    routes["hello_named"] = AsyncMethod.create(fn=hello_named)

    async def raises():
        msg = "oh, no!"
        raise RuntimeError(msg)

    routes["raises"] = AsyncMethod.create(fn=raises)

    async def check_current_request(id_should_be: str | int):
        req = current_request.get()
        return req is not None and req.id == id_should_be

    routes["check_current_request"] = AsyncMethod.create(fn=check_current_request)

    async def reflects_dict(value: dict):
        return value

    routes["reflects_dict"] = AsyncMethod.create(fn=reflects_dict)

    return routes


@pytest.mark.asyncio
async def test_basics():
    dispatcher = Dispatcher(routes=create_routes())

    resp = await dispatcher.dispatch(Request(method="nullary", id=0))
    assert resp is not None
    assert not resp.is_error
    assert resp.id == 0
    assert resp.result is None

    resp = await dispatcher.dispatch(Request(method="returns_list", id=1))
    assert resp is not None
    assert resp.id == 1
    assert resp.result == [1, 2, 3]

    resp = await dispatcher.dispatch(Request(method="returns_dict", id=2))
    assert resp is not None
    assert resp.id == 2
    assert resp.result == dict(a=1, b="2")

    resp = await dispatcher.dispatch(Request(method="returns_response", id=3))
    assert resp is not None
    assert resp.id == 3
    assert resp.result == "cool!"

    resp = await dispatcher.dispatch(Request(method="returns_model", id=4))
    assert resp is not None
    assert resp.id == 4
    assert isinstance(resp.result, ExampleModel)
    assert resp.result.field == "hello!"

    resp = await dispatcher.dispatch(Request(method="hello_positional", id=5, params=["george"]))
    assert resp is not None
    assert resp.result == "hello, george"

    resp = await dispatcher.dispatch(Request(method="hello_named", id=6, params=dict(name="george")))
    assert resp is not None
    assert resp.result == "hello, george"

    # Notifications do not get a response.
    resp = await dispatcher.dispatch(Request(method="hello_positional", params=["george"]))
    assert resp is None


@pytest.mark.asyncio
async def test_invalid_arguments():
    dispatcher = Dispatcher(routes=create_routes())

    # Params specified for a nullary function
    resp = await dispatcher.dispatch(Request(method="nullary", id=0, params=[1, 2, 3]))
    assert resp is not None
    assert resp.id == 0
    assert resp.result == unset
    assert isinstance(resp.error, Error)
    assert resp.error.code == ErrorCode.INVALID_PARAMS
    assert "positional" in str(resp.error.message)

    # Missing params for a function that takes positional params
    resp = await dispatcher.dispatch(Request(method="hello_positional", id=0))
    assert resp is not None
    assert isinstance(resp.error, Error)
    assert resp.error.code == ErrorCode.INVALID_PARAMS
    assert "missing" in str(resp.error.message)

    # Using named params for a function that takes positional params
    resp = await dispatcher.dispatch(Request(method="hello_positional", id=0, params=dict(a=1)))
    assert resp is not None
    assert isinstance(resp.error, Error)
    assert resp.error.code == ErrorCode.INVALID_PARAMS
    assert "should be an array" in str(resp.error.message)

    # Missing params for a function that takes named params
    resp = await dispatcher.dispatch(Request(method="hello_named", id=0))
    assert resp is not None
    assert isinstance(resp.error, Error)
    assert resp.error.code == ErrorCode.INVALID_PARAMS
    assert "missing" in str(resp.error.message)

    # Positional params for a function that takes named params
    resp = await dispatcher.dispatch(Request(method="hello_named", id=0, params=[1, 2, 3]))
    assert resp is not None
    assert isinstance(resp.error, Error)
    assert resp.error.code == ErrorCode.INVALID_PARAMS
    assert "should be an object" in str(resp.error.message)

    # A notification won't get a response, even if the request is invalid
    resp = await dispatcher.dispatch(Request(method="hello_named", params=[1, 2, 3]))
    assert resp is None


@pytest.mark.asyncio
async def test_not_found():
    dispatcher = Dispatcher(routes=create_routes())

    resp = await dispatcher.dispatch(Request(method="does_not_exist", id=0))
    assert resp is not None
    assert isinstance(resp.error, Error)
    assert resp.error.code == ErrorCode.METHOD_NOT_FOUND

    # A notification won't get a response if the method isn't found.
    resp = await dispatcher.dispatch(Request(method="does_not_exist"))
    assert resp is None


@pytest.mark.asyncio
async def test_exception():
    dispatcher = Dispatcher(routes=create_routes())

    resp = await dispatcher.dispatch(Request(method="raises", id=0))
    assert resp is not None
    assert isinstance(resp.error, Error)
    assert resp.error.code == ErrorCode.INTERNAL_ERROR
    assert "RuntimeError" in str(resp.error.message)
    assert "oh, no" in str(resp.error.message)

    # A notification won't get a response, even if the method returns an error.
    resp = await dispatcher.dispatch(Request(method="raises"))
    assert resp is None


@pytest.mark.asyncio
async def test_current_request():
    dispatcher = Dispatcher(routes=create_routes())

    resp = await dispatcher.dispatch(Request(method="check_current_request", id=42, params=[42]))
    assert resp is not None
    assert resp.result is True


@pytest.mark.asyncio
async def test_reflect_dict():
    dispatcher = Dispatcher(routes=create_routes())

    resp = await dispatcher.dispatch(Request(method="reflects_dict", id=42, params=[dict(a=1)]))
    assert resp is not None
    assert resp.result == dict(a=1)
