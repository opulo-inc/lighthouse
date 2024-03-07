# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.base.jsonrpc import Error, ErrorCodes, Request, Router, unset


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

    async def hello_positional(name):
        return f"hello, {name}"

    router.register("hello_positional", hello_positional)

    async def hello_named(*, name):
        return f"hello, {name}"

    router.register("hello_named", hello_named)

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

    resp = await router.dispatch(Request(method="hello_positional", id=3, params=["george"]))
    assert resp is not None
    assert resp.result == "hello, george"

    resp = await router.dispatch(Request(method="hello_named", id=3, params=dict(name="george")))
    assert resp is not None
    assert resp.result == "hello, george"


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
