/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * Basic RPC client for communicating with the host.
 *
 * This is the "lowest level" application-facing RPC client, most RPC users should use the higher-level interfaces
 * in `controller`, which provides better ergonomics by directly corresponding to a host-side RPC controller, and
 * automatically tracking the status of outstanding queries and mutations.
 *
 * This mostly composes bits of the JSON-RPC client and transports and adds connection status tracking and some
 * helpers for working with host URLs.
 *
 * The client is a singleton to make usage throughout components and stores simpler. The application's entry point
 * should call one of the `create*` functions to initialize the client. For normal operation, `createWebSocket`
 * should be used, whereas `createStub` can be used for testing and the gallery.
 */

import { DeferredPromise } from "@glimmer/common/async";
import type { IDisposable } from "@glimmer/common/disposable";
import { Client, FetchTransport, StubTransport, WebSocketNotifications } from "@glimmer/common/jsonrpc";
import type { NotificationCallback } from "@glimmer/common/jsonrpc/types";
import { ReconnectingWebSocket, toWebSocketURL, type ReconnectingWebSocketStatus } from "@glimmer/common/websocket";
import { create } from "@glimmer/common/yrsa";

let _client: Client | null = null;
const _clientPromise = new DeferredPromise<Client>();

/**
 * Initializes the client with a stub transport, suitable for testing and for the gallery.
 */
export function createStub(): { client: Client; transport: StubTransport } {
    const transport = new StubTransport();

    _client = new Client(transport, transport.channel);
    _clientPromise.resolve(_client);

    _statusStore.set({ status: "connected" });

    return { client: _client, transport };
}

/**
 * Initializes the client with a WebSocket transport for notifications and a fetch transport for queries and mutations.
 */
export function createWithWebSocketNotifications(url?: URL | null) {
    url ??= defaultHostURL;
    const wsUrl = toWebSocketURL(url);
    wsUrl.pathname += "/notifications";

    const ws = new ReconnectingWebSocket(wsUrl, {
        onConnected: () => {
            _statusStore.set({ status: "connected" });
        },
        onDisconnected: () => {
            _statusStore.set({ status: "connecting" });
        },
        onFailed: () => {
            _statusStore.set({ status: "failed" });
        },
    });

    const wsNotifications = new WebSocketNotifications(ws);
    const transport = new FetchTransport(url);

    _client = new Client(transport, wsNotifications.channel);
    _clientPromise.resolve(_client);

    _statusStore.set({ status: ws.status });

    return _client;
}

export type ConnectionStatus = ReconnectingWebSocketStatus;

const _statusStore = create<{ status: ConnectionStatus }>(() => ({
    status: "connecting",
}));

/** Reactive selector for the current connection status */
export const connectionStatus = _statusStore.leaves.status();

/** Reactive selector for whether the client is connected */
export const isConnected = _statusStore.select((s) => s.status === "connected");

const defaultHostURL = new URL("/rpc", window.location.href);

/**
 * Calls a method on the host via RPC.
 *
 * This is safe to use before the entry point has initialized the client, as it will wait for the client to be ready
 * before making the call.
 */
export async function call<T>(...args: Parameters<Client["call"]>): Promise<T> {
    const c = await _clientPromise;
    return await c.call<T>(...args);
}

/**
 * Subscribes to a notification from the host via RPC.
 *
 * This is safe to use before the entry point has initialized the client, as it will wait for the client to be ready
 * before subscribing.
 */
export function subscribe<T>(name: string, callback: NotificationCallback<T>) {
    let cancelled = false;
    let dispose: IDisposable | null = null;

    void _clientPromise.then((c) => {
        if (cancelled) return;
        dispose = c.subscribe<T>(name, callback);
    });

    return {
        dispose: () => {
            cancelled = true;
            dispose?.dispose();
        },
    };
}
