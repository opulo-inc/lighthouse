# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

from aiohttp import web

from .router import Router


@dataclass(repr=False, slots=True)
class HTTPJSONRPCPlugin:
    """Plugin for aiohttp that handles JSON-RPC over HTTP."""

    router: Router = field(default_factory=Router)

    def setup(self, app: web.Application, path: str = "/rpc"):
        app.add_routes(
            [
                web.post(path, self.handle_rpc),
            ]
        )

    async def handle_rpc(self, request: web.Request) -> web.Response:
        msg = await request.text()
        resp = await self.router.dispatch(msg)

        if resp is None:
            return web.Response()

        msg = resp.encode_or_raise()

        return web.Response(
            body=msg,
            content_type="application/json",
        )
