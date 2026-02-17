# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from aiohttp import web

from .dispatcher import Routes, handle


@dataclass(repr=False, slots=True)
class Plugin:
    """Plugin for aiohttp that handles JSON-RPC request & response over HTTP."""

    routes: Routes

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
        encoded_rpc_request = await request.text()

        encoded_rpc_response = await handle(
            self.routes,
            encoded_rpc_request,
        )

        return web.Response(
            body=encoded_rpc_response,
            content_type="application/json",
        )
