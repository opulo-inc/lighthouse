# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
import contextlib

import pytest

from glimmer.common import jsonrpc
from glimmer.common.aio.itertools_ext import aenumerate

from .notifications import Notifications


def test_latest():
    nots = Notifications()

    na = jsonrpc.Notification(name="na", value=1).prepare()
    nb = jsonrpc.Notification(name="nb", value=1).prepare()
    na2 = jsonrpc.Notification(name="na", value=2).prepare()

    assert nots.latest_from("na") is None
    assert nots.latest_from("nb") is None

    nots.send(na)
    assert nots.latest_from("na") == na
    assert nots.latest_from("nb") is None

    nots.send(nb)
    assert nots.latest_from("na") == na
    assert nots.latest_from("nb") == nb

    nots.send(na2)
    assert nots.latest_from("na") == na2
    assert nots.latest_from("nb") == nb


@contextlib.asynccontextmanager
async def relay(notifier: Notifications):
    async with asyncio.TaskGroup() as tg:
        relayer = asyncio.create_task(notifier.relay())
        # let relayer run at least once to drain outstanding messages.
        await asyncio.sleep(0)
        try:
            yield tg
        finally:
            relayer.cancel()


async def subscribe_count(notifier: Notifications, count: int):
    async def subscriber():
        async for n, notif in aenumerate(notifier.subscribe(), 1):
            yield notif
            if n >= count:
                break

    async with asyncio.timeout(1):
        return [notif.original async for notif in subscriber()]


@pytest.mark.asyncio
async def test_publish_subscribe():
    notes = Notifications()

    async with relay(notes):
        na1 = jsonrpc.Notification(name="a", value=1)

        subscriber_task = asyncio.create_task(subscribe_count(notes, 1))
        await asyncio.sleep(0)  # let the subscriber start

        notes.send(na1)

        seen = await subscriber_task

    assert seen == [na1]


@pytest.mark.asyncio
async def test_subscribe_with_existing_state():
    nots = Notifications()

    # Publish the message before any subscriber subscribes
    na1 = jsonrpc.Notification(name="a", value=1)
    nots.send(na1)

    async with relay(nots):
        # Subscriber should immediately receive the existing notification upon subscribing
        seen = await subscribe_count(nots, 1)

    assert seen == [na1]
