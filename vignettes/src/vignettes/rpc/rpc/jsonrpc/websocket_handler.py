# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from vignettes.rpc.rpc.websocket import WebSocketHandler

from .dispatcher import Dispatcher
from .messages import Request, Response


class JSONRPCWebSocketHandler(WebSocketHandler):
    """Bridge between WebSockets and JSON-RPC

    Handles incoming JSON-RPC requests from a WebSocket connection and
    passes them on to the Dispatcher, and handles sending responses back to the
    client over WebSocket.
    """

    def __init__(self, dispatcher: Dispatcher):
        super().__init__()
        self.dispatcher = dispatcher

    async def on_message(self, msg: str):
        req = Request.decode(msg)

        if isinstance(req, Response):
            self.send(req)
            return

        resp = await self.dispatcher.dispatch(req)

        if resp is not None:
            self.send(resp)

    def send(self, resp: Response):
        super().send(resp.encode())
