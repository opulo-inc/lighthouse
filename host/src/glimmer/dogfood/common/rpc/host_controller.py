# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ulid import ULID

from glimmer.common import system_info
from glimmer.common.schema import Schema

from .marks import controller, method
from .tracker import Span

if TYPE_CHECKING:
    from .service import Service


def setup(service: Service):
    service.register(
        HostController(service=service),
    )

    # NOTE: The only notifications currently wired up are just for busy state, since its the only one the client
    # actually uses.

    def notify(*args, **kwargs):
        service.notify("host", [Host.from_service(service)])

    service.blocking_tracker.on_started.add_listener(notify)
    service.blocking_tracker.on_completed.add_listener(notify)


@controller(prefix="host")
@dataclass(kw_only=True, repr=False, slots=True)
class HostController:
    service: Service

    @method
    async def system_info(self) -> system_info.SystemInfo:
        return system_info.system_info()

    @method
    async def get(self) -> Host:
        return Host.from_service(self.service)


class Host(Schema, frozen=True):
    started_ms: int
    clients: int
    current_blocking_call: BlockingCall | None = None
    last_blocking_call: BlockingCall | None = None
    busy: bool

    @classmethod
    def from_service(cls, service: Service):
        current_blocking_call = service.blocking_tracker.last_pending
        last_blocking_call = service.blocking_tracker.last_completed

        return Host(
            started_ms=service.start_ms,
            clients=service.client_count,
            current_blocking_call=BlockingCall.from_span(current_blocking_call),
            last_blocking_call=BlockingCall.from_span(last_blocking_call),
            busy=current_blocking_call is not None,
        )


class BlockingCall(Schema, frozen=True):
    ulid: ULID
    name: str
    started_ms: int
    finished_ms: int | None
    duration_ms: int

    @classmethod
    def from_span(cls, span: Span | None):
        if span is None:
            return None

        return cls(
            ulid=span.ulid,
            name=span.name,
            started_ms=span.started_ms,
            finished_ms=span.finished_ms,
            duration_ms=span.duration_ms,
        )
