# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from typing import override

from glimmer.base.web import AbstractWebSocketHandler

from .messages import Request, Response, ValidationError
from .router import Router


class JSONRPCWebSocketHandler(AbstractWebSocketHandler):
    """Bridge between WebSockets and JSON-RPC

    Handles incoming JSON-RPC requests from a WebSocket connection and
    passes them on to the Router, and handles sending responses back to the
    client over WebSocket.
    """

    def __init__(self, router: Router):
        super().__init__()
        self.router = router

    @override
    async def on_message(self, msg: str):
        try:
            req = Request.decode(msg)
        except ValidationError as err:
            self.send(Response.from_validation_error(err))
            return

        resp = await self.router.dispatch(req)

        if resp is not None:
            self.send(resp)

    @override
    async def on_error(self, exc: Exception):
        pass

    @override
    async def on_close(self):
        pass

    def send(self, msg: Response):
        super().send_str(msg.encode())
