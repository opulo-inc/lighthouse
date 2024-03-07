# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.base.jsonrpc import Error, ErrorCodes, Request, Response, Router, current_request, unset


def make_router():
    router = Router()

    async def nullary():
        return None

    router.register("nullary", nullary)

    async def returns_list():
        return [1, 2, 3]

    router.register("returns_list", returns_list)

    async def returns_dict():
        return dict(a=1, b="2")

    router.register("returns_dict", returns_dict)

    async def returns_response():
        return Response(id=0, result="cool!")

    router.register("returns_response", returns_response)

    async def hello_positional(name):
        return f"hello, {name}"

    router.register("hello_positional", hello_positional)

    async def hello_named(*, name):
        return f"hello, {name}"

    router.register("hello_named", hello_named)

    async def raises():
        msg = "oh, no!"
        raise RuntimeError(msg)

    router.register("raises", raises)

    async def check_current_request(id_should_be):
        req = current_request.get()
        return req is not None and req.id == id_should_be

    router.register("check_current_request", check_current_request)

    return router


@pytest.mark.asyncio()
async def test_dispatch_basics():
    router = make_router()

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

    resp = await router.dispatch(Request(method="hello_positional", id=4, params=["george"]))
    assert resp is not None
    assert resp.result == "hello, george"

    resp = await router.dispatch(Request(method="hello_named", id=5, params=dict(name="george")))
    assert resp is not None
    assert resp.result == "hello, george"

    # Notifications do not get a response.
    resp = await router.dispatch(Request(method="hello_positional", params=["george"]))
    assert resp is None


@pytest.mark.asyncio()
async def test_dispatch_invalid_arguments():
    router = make_router()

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
    assert "unexpected keyword" in str(resp.error.message)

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
    assert "positional" in str(resp.error.message)

    # A notification won't get a response, even if the request is invalid
    resp = await router.dispatch(Request(method="hello_named", params=[1, 2, 3]))
    assert resp is None


@pytest.mark.asyncio()
async def test_dispatch_not_found():
    router = make_router()

    resp = await router.dispatch(Request(method="does_not_exist", id=0))
    assert resp is not None
    assert isinstance(resp.error, Error)
    assert resp.error.code == ErrorCodes.METHOD_NOT_FOUND

    # A notification won't get a response if the method isn't found.
    resp = await router.dispatch(Request(method="does_not_exist"))
    assert resp is None


@pytest.mark.asyncio()
async def test_dispatch_exception():
    router = make_router()

    resp = await router.dispatch(Request(method="raises", id=0))
    assert resp is not None
    assert isinstance(resp.error, Error)
    assert resp.error.code == ErrorCodes.INTERNAL_ERROR
    assert "RuntimeError" in str(resp.error.message)
    assert "oh, no" in str(resp.error.message)

    # A notification won't get a response, even if the method returns an error.
    resp = await router.dispatch(Request(method="raises"))
    assert resp is None


@pytest.mark.asyncio()
async def test_dispatch_current_request():
    router = make_router()

    resp = await router.dispatch(Request(method="check_current_request", id=42, params=[42]))
    assert resp is not None
    assert resp.result is True
