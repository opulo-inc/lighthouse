/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Connection, type IConnection, type ConnectionState as JSONRPCConnectionState } from "@glimmer/common/jsonrpc";
import { Store } from "@glimmer/common/store";
import { relativeWebSocketURL } from "@glimmer/common/websocket";

let _globalConnection: IConnection;

export function getConnection() {
    return _globalConnection;
}

export function setConnection(connection: IConnection) {
    _globalConnection = connection;
}

export function defaultMakeConnection(): IConnection {
    const host = window.location.host;

    if (host.includes("0.0.0.0") || host.includes("localhost") || host.includes("127.0.0.1")) {
        return new Connection("ws://localhost:8080/rpc");
    } else {
        return new Connection(relativeWebSocketURL("/rpc"));
    }
}

export type ConnectionState = {
    state: JSONRPCConnectionState;
    url: string;
    error: string | undefined;
};

export class ConnectionStore extends Store<ConnectionState> {
    constructor() {
        super();
        this.state = {
            state: "none",
        };
    }

    public initialize() {
        const conn = this.connection;
        conn.onStateChange((state) => {
            this.state = { state, url: conn.url, error: conn.error?.message };
        });
        this.state = { state: conn.state, url: conn.url, error: conn.error?.message };
    }

    public get connection() {
        return getConnection();
    }

    public get connected() {
        return this.state.state == "ready";
    }
}

export const connectionStore = new ConnectionStore();
