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
import { FetchTransport } from "./fetch-transport";
import { StubTransport } from "./stub-transport";
import { WebSocketNotifications } from "./websocket-notifications";

suite("jsonrpc.client", function () {
    test("calls", async function () {
        const fetchCalled = new DeferredPromise<{ url: URL; options: RequestInit }>();

        // eslint-disable-next-line @typescript-eslint/require-await
        const fetchImpl = async (url: URL | string, options: RequestInit) => {
            fetchCalled.resolve({ url: new URL(url), options });
            return new Response(JSON.stringify({ id: 1, result: [4, 5, 6], ts: 0 }));
        };

        const url = new URL("http://example.local/rpc");
        const transport = new FetchTransport(url, true, fetchImpl);
        const client = new Client(transport);

        const req = client.call("test-method", { a: 1, b: 2, c: 3 });

        const resp = await req;
        assert.deepEqual(resp, [4, 5, 6]);

        const called = await fetchCalled;

        assert.equal(called.url.href, "http://example.local/rpc/test-method");
        assert.equal(called.options.method, "POST");
        assert.equal((called.options.headers as Record<string, string>)?.["Content-Type"], "application/json");
    });

    test("call with error", async function () {
        const fetchCalled = new DeferredPromise<{ url: URL; options: RequestInit }>();

        // eslint-disable-next-line @typescript-eslint/require-await
        const fetchImpl = async (url: URL | string, options: RequestInit) => {
            fetchCalled.resolve({ url: new URL(url), options });
            return new Response(JSON.stringify({ id: 1, ts: 0, error: { code: -1, message: "Test error" } }));
        };

        const url = new URL("http://example.local/rpc");
        const transport = new FetchTransport(url, true, fetchImpl);
        const client = new Client(transport);

        const req = client.call("test-method", { a: 1, b: 2, c: 3 });

        try {
            await req;
            assert.fail("Expected an error to be thrown");
        } catch (err) {
            assert.instanceOf(err, Error);
            assert.include(err.message, "Test error");
        }
    });

    test("notifications", async function () {
        const url = new URL("ws://localhost:8080");
        const server = new Server(url.href);
        const ws = new ReconnectingWebSocket(url);
        const wsNotifications = new WebSocketNotifications(ws);
        const connected = new Barrier();
        const readyForNotification = new Barrier();

        server.on("connection", (socket) => {
            connected.open();
            void readyForNotification.then(() => {
                socket.send(
                    JSON.stringify({
                        name: "test-notification",
                        value: [4, 5, 6],
                    }),
                );
            });
        });

        await connected;

        assert.isTrue(ws.status == "connected");

        const client = new Client(new StubTransport(), wsNotifications.channel);

        const gotNotification = new DeferredPromise<unknown>();
        client.subscribe("test-notification", (value) => gotNotification.resolve(value));

        readyForNotification.open();

        const notification = await gotNotification;
        assert.deepEqual(notification, [4, 5, 6]);
    });

    test("stub", async function () {
        const transport = new StubTransport();
        const client = new Client(transport);

        transport.stub("test-method", (request) => {
            assert.deepEqual(request.params, { a: 1, b: 2, c: 3 });
            return { result: [4, 5, 6] };
        });

        const resp = await client.call("test-method", { a: 1, b: 2, c: 3 });
        assert.deepEqual(resp, [4, 5, 6]);
    });
});
