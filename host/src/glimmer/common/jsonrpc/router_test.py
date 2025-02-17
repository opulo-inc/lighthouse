# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# type: ignore[reportUnusedFunction]

import pydantic
import pytest

from . import Error, ErrorCodes, Request, Response, Router, current_request, unset


class ExampleModel(pydantic.BaseModel):
    field: str


def create_router() -> Router:
    router = Router()

    @router.register()
    async def nullary():
        return None

    @router.register()
    async def returns_list():
        return [1, 2, 3]

    @router.register()
    async def returns_dict():
        return dict(a=1, b="2")

    @router.register()
    async def returns_response():
        return Response(id=0, result="cool!")

    @router.register()
    async def returns_model():
        return ExampleModel(field="hello!")

    @router.register()
    async def hello_positional(name: str, /):
        return f"hello, {name}"

    @router.register()
    async def hello_named(*, name: str):
        return f"hello, {name}"

    @router.register()
    async def raises():
        msg = "oh, no!"
        raise RuntimeError(msg)

    @router.register()
    async def check_current_request(id_should_be: str | int):
        req = current_request.get()
        return req is not None and req.id == id_should_be

    @router.register()
    async def reflects_dict(value: dict):
        return value

    return router


@pytest.mark.asyncio
async def test_dispatch_basics():
    router = create_router()

    resp = await router.dispatch(Request(method="nullary", id=0))
    assert resp is not None
    assert not resp.is_error
    assert resp.id == 0
    assert resp.result is None

    resp = await router.dispatch(Request(method="returns_list", id=1))
    assert resp is not None
    assert resp.id == 1
    assert resp.result == [1, 2, 3]

    resp = await router.dispatch(Request(method="returns_dict", id=2))
    assert resp is not None
    assert resp.id == 2
    assert resp.result == dict(a=1, b="2")

    resp = await router.dispatch(Request(method="returns_response", id=3))
    assert resp is not None
    assert resp.id == 3
    assert resp.result == "cool!"

    resp = await router.dispatch(Request(method="returns_model", id=4))
    assert resp is not None
    assert resp.id == 4
    assert isinstance(resp.result, ExampleModel)
    assert resp.result.field == "hello!"

    resp = await router.dispatch(Request(method="hello_positional", id=5, params=["george"]))
    assert resp is not None
    assert resp.result == "hello, george"

    resp = await router.dispatch(Request(method="hello_named", id=6, params=dict(name="george")))
    assert resp is not None
    assert resp.result == "hello, george"

    # Notifications do not get a response.
    resp = await router.dispatch(Request(method="hello_positional", params=["george"]))
    assert resp is None


@pytest.mark.asyncio
async def test_dispatch_invalid_arguments():
    router = create_router()

    # Params specified for a nullary function
    resp = await router.dispatch(Request(method="nullary", id=0, params=[1, 2, 3]))
    assert resp is not None
    assert resp.id == 0
    assert resp.result == unset
    assert isinstance(resp.error, Error)
    assert resp.error.code == ErrorCodes.INVALID_PARAMS
    assert "positional" in str(resp.error.message)

    # Missing params for a function that takes positional params
    resp = await router.dispatch(Request(method="hello_positional", id=0))
    assert resp is not None
    assert isinstance(resp.error, Error)
    assert resp.error.code == ErrorCodes.INVALID_PARAMS
    assert "missing" in str(resp.error.message)

    # Using named params for a function that takes positional params
    resp = await router.dispatch(Request(method="hello_positional", id=0, params=dict(a=1)))
    assert resp is not None
    assert isinstance(resp.error, Error)
    assert resp.error.code == ErrorCodes.INVALID_PARAMS
    assert "params should be a list" in str(resp.error.message)

    # Missing params for a function that takes named params
    resp = await router.dispatch(Request(method="hello_named", id=0))
    assert resp is not None
    assert isinstance(resp.error, Error)
    assert resp.error.code == ErrorCodes.INVALID_PARAMS
    assert "missing" in str(resp.error.message)

    # Positional params for a function that takes named params
    resp = await router.dispatch(Request(method="hello_named", id=0, params=[1, 2, 3]))
    assert resp is not None
    assert isinstance(resp.error, Error)
    assert resp.error.code == ErrorCodes.INVALID_PARAMS
    assert "params should be a dict" in str(resp.error.message)

    # A notification won't get a response, even if the request is invalid
    resp = await router.dispatch(Request(method="hello_named", params=[1, 2, 3]))
    assert resp is None


@pytest.mark.asyncio
async def test_dispatch_not_found():
    router = create_router()

    resp = await router.dispatch(Request(method="does_not_exist", id=0))
    assert resp is not None
    assert isinstance(resp.error, Error)
    assert resp.error.code == ErrorCodes.METHOD_NOT_FOUND

    # A notification won't get a response if the method isn't found.
    resp = await router.dispatch(Request(method="does_not_exist"))
    assert resp is None


@pytest.mark.asyncio
async def test_dispatch_exception():
    router = create_router()

    resp = await router.dispatch(Request(method="raises", id=0))
    assert resp is not None
    assert isinstance(resp.error, Error)
    assert resp.error.code == ErrorCodes.INTERNAL_ERROR
    assert "RuntimeError" in str(resp.error.message)
    assert "oh, no" in str(resp.error.message)

    # A notification won't get a response, even if the method returns an error.
    resp = await router.dispatch(Request(method="raises"))
    assert resp is None


@pytest.mark.asyncio
async def test_dispatch_current_request():
    router = create_router()

    resp = await router.dispatch(Request(method="check_current_request", id=42, params=[42]))
    assert resp is not None
    assert resp.result is True


@pytest.mark.asyncio
async def test_dispatch_reflects_dict():
    router = create_router()

    resp = await router.dispatch(Request(method="reflects_dict", id=42, params=[dict(a=1)]))
    assert resp is not None
    assert resp.result == dict(a=1)
