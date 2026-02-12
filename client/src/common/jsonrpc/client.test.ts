/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Barrier, DeferredPromise } from "@glimmer/common/async";
import { assert } from "chai";
import { Server } from "mock-socket";
import { ReconnectingWebSocket } from "../websocket";
import { Client } from "./client";
import { WebSocketTransport } from "./websocket";

suite("jsonrpc.Connection", function () {
    test("basics", async function () {
        const url = new URL("ws://localhost:8080");
        const server = new Server(url.href);
        const ws = new ReconnectingWebSocket(url);
        const transport = new WebSocketTransport(ws);
        const connected = new Barrier();
        const gotMessage = new DeferredPromise();

        server.on("connection", (socket) => {
            connected.open();
            socket.on("message", (data) => {
                gotMessage.resolve(data);
                socket.send(
                    JSON.stringify({
                        jsonrpc: "2.0",
                        id: 1,
                        result: [4, 5, 6],
                    }),
                );
            });
        });

        await connected;

        assert.isTrue(ws.status == "connected");

        const client = new Client(url, transport);

        const req = client.call("test-method", [1, 2, 3]);

        const sentData = await gotMessage;
        assert.equal(sentData, `{"jsonrpc":"2.0","method":"test-method","id":1,"params":[1,2,3]}`);

        const resp = await req;
        assert.deepEqual(resp, [4, 5, 6]);
    });
});
