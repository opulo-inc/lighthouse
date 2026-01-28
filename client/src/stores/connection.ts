/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { later } from "@glimmer/common/async";
import type { IDisposable } from "@glimmer/common/disposable";
import {
    Connection,
    ConnectionStub,
    type IConnection,
    type ConnectionState as JSONRPCConnectionState,
} from "@glimmer/common/jsonrpc";
import type { NotificationCallback } from "@glimmer/common/jsonrpc/types";
import { relativeWebSocketURL } from "@glimmer/common/websocket";
import { create, type Unsubscribe } from "@glimmer/common/yrsa";

declare global {
    interface Window {
        glimmerRpc: IConnection;
    }
}

export type ConnectionState = {
    state: JSONRPCConnectionState;
    url: string | null;
    error: string | null;
};

export type ConnectionActions = {
    initialize: (connection: IConnection) => void;
    getConnection: () => IConnection;
    isConnected: () => boolean;
};

export type ConnectionStore = ConnectionState & ConnectionActions;

export const connectionStore = create<ConnectionStore>(({ get, set }) => {
    let connection: IConnection;
    let disconnect: IDisposable | null = null;

    const initialize = (_connection: IConnection) => {
        connection = _connection;
        disconnect?.dispose();
        disconnect = connection.onStateChange((state) => {
            set({
                state: state,
                url: connection.url ?? null,
                error: connection.error?.message ?? null,
            });
        });

        // Exposes the RPC connection via `window.glimmerRpc` so it can be used for debugging in the browser devtools.
        window.glimmerRpc = connection;
        console.log("RPC connection available on window.glimmerRpc", window.glimmerRpc);
    };

    return {
        state: "none",
        url: null,
        error: null,
        initialize: initialize,
        getConnection: () => connection,
        isConnected: () => get().state === "ready",
    };
});

/* Selectors */

export const selectConnected = connectionStore.select(({ isConnected }) => isConnected());

/* Helpers */

export function createDefaultConnection(): IConnection {
    const location = window.location;

    if (location.port) {
        return new Connection(`ws://${location.hostname}:8080/rpc`);
    } else {
        return new Connection(relativeWebSocketURL("/rpc"));
    }
}

export function initializeWithDefaultConnection() {
    const connection = createDefaultConnection();
    connectionStore.get().initialize(connection);
    return connection;
}

export function initializeWithStubConnection() {
    const connection = new ConnectionStub();
    connectionStore.get().initialize(connection);
    return connection;
}

/**
 * A shortcut for getting the connection.
 */
export function getConnection() {
    return connectionStore.get().getConnection();
}

/**
 * A shortcut for calling `getConnection().call(...)`.
 */
export function connectionCall<T>(...args: Parameters<IConnection["call"]>) {
    return getConnection().call<T>(...args);
}

/**
 * Listen for the client to connect to the host over RPC.
 *
 * The listener is called when the "connected" state changes from false to true, or, if the connected state is already
 * true, it will be called immediately.
 *
 * It's called with the Connection so that the listener can easily set up further subscriptions to RPC notifications.
 *
 * Additionally, the listener can return a Disposable that will be automatically cleaned up whenever re-connection happens.
 */
export function onConnect(listener: (connection: IConnection) => Promise<IDisposable | void> | IDisposable | void) {
    let disposable: IDisposable | null = null;
    const callback = async (state: boolean, previous: boolean) => {
        if (state && !previous) {
            disposable?.dispose();
            disposable = (await listener(getConnection())) ?? null;
        }
    };

    // If we're already connected, call the listener.
    // TODO: It might make sense to eventually push this kind of logic into the Event/Emitter types
    if (selectConnected.get()) {
        later(async () => {
            await callback(true, false);
        });
    }

    return selectConnected.subscribe(callback);
}

/**
 * A further shortcut for `onConnect()`, it creates an RPC event subscription when the client connects.
 *
 * An additional callback can be passed to execute some code after the subscription is set up.
 */
export function subscribeOnConnect<T>(
    name: string,
    callback: NotificationCallback<T>,
    onConnectCallback?: (connection: IConnection) => Promise<void> | void,
): Unsubscribe {
    return onConnect(async (connection) => {
        const dispose = connection.subscribe(name, callback);
        await onConnectCallback?.(connection);
        return dispose;
    });
}

/** Replaces any returned URLs from the host with the appropriate host name */
export function fixupHostname(url: URL | string): URL {
    const modified = new URL(url);

    if (modified.hostname === "0.0.0.0" || modified.hostname == "localhost" || modified.hostname == "127.0.0.1") {
        modified.hostname = window.location.hostname;
    }

    return modified;
}

export function resolveHostUrl(url: URL | string): URL {
    const hostUrlStr = connectionStore.get().url;
    if (!hostUrlStr) {
        throw new Error("Cannot resolve host URL: not connected");
    }
    const hostUrl = new URL(hostUrlStr);
    const modified = new URL(url, window.location.href);

    modified.hostname = hostUrl.hostname;
    modified.port = hostUrl.port;

    return modified;
}
