# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from aiohttp import web

from .dispatcher import Dispatcher


@dataclass(repr=False, slots=True)
class Plugin:
    """Plugin for aiohttp that handles JSON-RPC over HTTP."""

    dispatcher: Dispatcher

    def setup(self, app: web.Application, path: str = "/rpc"):
        app.add_routes(
            [
                web.post(path, self.handle_rpc),
                # Add an extra route to handle method names in the path, e.g. /rpc/methodName, which isn't used
                # by the host but is useful for debugging and logging.
                web.post(path + r"/{method}", self.handle_rpc),
            ]
        )

    async def handle_rpc(self, request: web.Request) -> web.Response:
        msg = await request.text()
        resp = await self.dispatcher.dispatch(msg)

        if resp is None:
            return web.Response()

        msg = resp.encode()

        return web.Response(
            body=msg,
            content_type="application/json",
        )
