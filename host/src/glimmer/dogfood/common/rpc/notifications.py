# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
import contextlib
import queue
from collections.abc import AsyncGenerator, Mapping
from dataclasses import dataclass, field
from typing import Any

import aiohttp.web

from glimmer.common import jsonrpc, logging
from glimmer.common.aio.scoped_executor import scoped_executor, to_thread
from glimmer.common.aio.tasks import background_task
from glimmer.common.events import Emitter

log = logging.named("rpc.notifier")


@dataclass
class Notifications:
    """
    Gathers notifications on channels and relays them to RPC clients asynchronously.

    Notifications are sent to specific named **channels** (matching the notification name), and the most recent
    notification for each channel is retained and delivered to new subscribers upon subscription. The state of all
    channels can be considered the current state of the world for RPC clients.

    - `notify()` can be called from any thread and enqueues the notification for the relayer.
    - `relay()` is a long-running task that pulls notifications from the relay queue and broadcasts it to each
       subscriber's queue. This must be started in the same event loop as the web server.
    - `subscribe()` creates a new subscriber queue that receives all subsequent notifications and yields them
       asynchronously, intended to be wired directly into `aiohttp_jsonrpc.WebsocketNotifications` or similar.

    Note:
    - `subscribe()` will first yield the latest notification for all channels and then continue yielding new
      notifications as they arrive. This ensures that new clients or reconnections can *always* fetch the current state,
      but also means that this keeps at least the most recent message for each channel name in memory.
    - It is safe to call `notify()` before the relay task / web server starts, notifications will be queued and
      delivered once the relay task is running. Keep in mind that the relay task will still deliver "stale"
      notifications as it catches up with the queue.
    - It is likewise safe to call `notify()` after the relay task / web server stops, as the queue will be closed so
      notifications will be discarded.
    - `notify()`/`publish()` pays the cost of encoding the notification up-front, so any issues with serialization will
      be raised immediately and the relay/delivery tasks won't have to independently encode the message.
    """

    _latest: dict[str, jsonrpc.PreparedNotification] = field(default_factory=dict, init=False, repr=False)
    _relay_q: queue.Queue[jsonrpc.PreparedNotification] = field(default_factory=queue.Queue, init=False, repr=False)
    _subscriber_qs: set[asyncio.Queue[jsonrpc.PreparedNotification]] = field(
        default_factory=set, init=False, repr=False
    )

    on_notify: Emitter[jsonrpc.PreparedNotification] = field(default_factory=Emitter, init=False, repr=False)
    """Fires whenever a new notification is enqueued, used for monitoring, logging, or testing."""

    def setup_app(self, app: aiohttp.web.Application):
        """Sets up the relay task to run with the aiohttp application context."""

        async def relay_ctx(app):
            async with background_task(self.relay()):
                yield

        app.cleanup_ctx.append(relay_ctx)

    async def relay(self):
        """Background task for relaying notifications from the relay queue to subscriber queues.

        Should generally be started via `setup_app()` in the context of an aiohttp application.
        """
        log.debug("relay task started")

        try:
            async for message in _stream_queue(self._relay_q):
                await self._broadcast(message)
        finally:
            log.debug("relay task stopped")

    def latest(self) -> Mapping[str, jsonrpc.PreparedNotification]:
        return dict(self._latest)

    def latest_from(self, name: str) -> jsonrpc.PreparedNotification | None:
        """Returns the latest prepared notification for the given channe."""
        return self._latest.get(name)

    def notify(self, name: str, value: Any):
        """Convenience method for creating and sending a notification."""
        message = jsonrpc.Notification(name=name, value=value)
        self.send(message)

    def send(self, message: jsonrpc.Notification | jsonrpc.PreparedNotification):
        """lower-level method for sending already constructed `jsonrpc.Notification`s"""
        match message:
            case jsonrpc.Notification() as msg:
                prepared = msg.prepare()
            case jsonrpc.PreparedNotification() as prepared:
                pass

        self._latest[prepared.original.name] = prepared

        self.on_notify.emit(prepared)

        with contextlib.suppress(queue.ShutDown):
            self._relay_q.put_nowait(prepared)

    async def _broadcast(self, message: jsonrpc.PreparedNotification):
        for q in list(self._subscriber_qs):
            # TODO: timeouts, limits?
            await q.put(message)

    async def subscribe(self, *, include_latest: bool = True) -> AsyncGenerator[jsonrpc.PreparedNotification]:
        """Creates a single subscriber that receives a copy of each notification sent."""

        q = asyncio.Queue()

        # Sending the latest state may take some time, so the subscriber's queue is added to the client list before so
        # that it catches any updates that happen while the latest state is being sent.
        self._subscriber_qs.add(q)

        try:
            if include_latest:
                for message in self._latest.values():
                    yield message
                log.debug("sent latest notifications")

            while True:
                message = await q.get()
                yield message

        finally:
            self._subscriber_qs.discard(q)


async def _stream_queue[T](q: queue.Queue[T]) -> AsyncGenerator[T]:
    async with scoped_executor() as executor:
        try:
            while True:
                try:
                    value = await to_thread(executor, q.get)
                    yield value

                except queue.Empty:
                    continue

                except queue.ShutDown:
                    break
        finally:
            # This is important, as it ensures that the `to_thread(..., q.get)` call will unblock before the
            # executor is shut down.
            q.shutdown(immediate=True)
