/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { IDisposable } from "@glimmer/common/disposable";
import { Connection, type IConnection, type ConnectionState as JSONRPCConnectionState } from "@glimmer/common/jsonrpc";
import { relativeWebSocketURL } from "@glimmer/common/websocket";
import { create } from "@glimmer/common/yrsa";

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

export type ConnectionStoreState = ConnectionState & ConnectionActions;

export const connectionStore = create<ConnectionStoreState>(({ get, set }) => {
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

export const selectConnectionReady = connectionStore.select(({ isConnected }) => isConnected());

/* Global helpers */

export function getConnection() {
    return connectionStore.get().getConnection();
}

export function createDefaultConnection(): IConnection {
    const host = window.location.host;

    if (host.includes("0.0.0.0") || host.includes("localhost") || host.includes("127.0.0.1")) {
        return new Connection("ws://localhost:8080/rpc");
    } else {
        return new Connection(relativeWebSocketURL("/rpc"));
    }
}
