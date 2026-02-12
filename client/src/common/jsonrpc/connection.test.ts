/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Barrier, DeferredPromise } from "@glimmer/common/async";
import { assert } from "chai";
import { Server } from "mock-socket";
import { WebSocketConnection } from "./connection";

suite("jsonrpc.Connection", function () {
    test("basics", async function () {
        const url = "ws://localhost:8080";
        const server = new Server(url);
        const conn = new WebSocketConnection(url);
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

        await conn.connect();
        await connected;
        assert.isTrue(conn.connected);

        const req = conn.call("test-method", [1, 2, 3]);

        const sentData = await gotMessage;
        assert.equal(sentData, `{"jsonrpc":"2.0","method":"test-method","id":1,"params":[1,2,3]}`);

        const resp = await req;
        assert.deepEqual(resp, [4, 5, 6]);
    });
});
