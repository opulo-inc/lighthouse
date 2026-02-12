/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * RPC client for communicating with the host.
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
import { Client, TransportStub, WebSocketTransport } from "@glimmer/common/jsonrpc";
import type { NotificationCallback } from "@glimmer/common/jsonrpc/types";
import {
    ReconnectingWebSocket,
    relativeWebSocketURL,
    type ReconnectingWebSocketStatus,
} from "@glimmer/common/websocket";
import { create } from "@glimmer/common/yrsa";

let _client: Client | null = null;
const _clientPromise = new DeferredPromise<Client>();

/**
 * Initializes the client with a stub transport, suitable for testing and for the gallery.
 */
export function createStub(): { client: Client; transport: TransportStub } {
    const transport = new TransportStub();

    _client = new Client(new URL("stub://"), transport);
    _clientPromise.resolve(_client);

    _statusStore.set({ status: "connected" });

    return { client: _client, transport };
}

/**
 * Initializes the client with a websocket connection to the host.
 */
export function createWebSocket(url?: URL | null) {
    url ??= defaultHostURL;

    const ws = new ReconnectingWebSocket(url, {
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

    const transport = new WebSocketTransport(ws);

    _client = new Client(url, transport);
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

const defaultHostURL = window.location.port
    ? /* Special case for development where the host and client are running on different ports */
      new URL(`ws://${window.location.hostname}:8080/rpc`)
    : /* Otherwise, same port, just with ws:// and the correct path */
      relativeWebSocketURL("/rpc");

/**
 * Calls a method on the host via RPC.
 *
 * This is safe to use before the entry point has initialized the client, as it will wait for the client to be ready
 * before making the call.
 */
export async function call<T>(...args: Parameters<Client["call"]>): Promise<T> {
    const c = await _clientPromise;
    return c.call<T>(...args);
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

/**
 * Subscribes to a notification from the host via RPC, and also immediately calls the callback with the initial value
 * returned from `getInitial`.
 *
 * This is safe to use before the entry point has initialized the client, as it will wait for the client to be ready
 * before subscribing and getting the initial value.
 */
export function subscribeWithInitial<T>(
    name: string,
    callback: NotificationCallback<T>,
    getInitial: () => PromiseLike<T>,
) {
    const dispose = subscribe<T>(name, callback);

    getInitial().then((initial) => callback(initial, { method: name, params: initial }));

    return dispose;
}

/**
 * Resolves a URL to a host-side resource.
 *
 * This is most useful in the case where the host and the client are running on different ports, such as during
 * development. This specifically handles two cases:
 *
 * 1. The host may provide relative URLs, which need to be resolved against the host URL, not the client URL. This
 *    is the case with host-managed images.
 * 2. The host may provide a URL like `http://0.0.0.0:8081/stream` which needs to be rewritten to have the correct
 *    hostname in order to be accessible from the client. This is the case for ustreamer URLs.
 *
 * In both cases, this function will rewrite the URL to have the same hostname and port as the host URL, while keeping the rest of the path and query intact.
 */
export function resolveHostUrl(url: URL | string): URL {
    const hostUrl = _client?.url;
    if (!hostUrl) {
        throw new Error("Cannot resolve host URL, no client available");
    }
    const modified = new URL(url, window.location.href);

    modified.hostname = hostUrl.hostname;
    modified.port = hostUrl.port;

    return modified;
}
