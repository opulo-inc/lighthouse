/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Connection } from "../base/jsonrpc/connection";
import { relativeWebSocketURL } from "../base/websocket";

export function defaultMakeConnection() {
    const host = window.location.host;

    if (
        host.includes("0.0.0.0") ||
        host.includes("localhost") ||
        host.includes("127.0.0.1")
    ) {
        return new Connection("ws://localhost:8080/rpc");
    } else {
        return new Connection(relativeWebSocketURL("/rpc"));
    }
}

export class GlimmerRPC {
    constructor(public connection: Connection) {}

    public async system_info() {
        return (await this.connection.call("host.system_info", [])) as Record<
            string,
            any
        >;
    }
}
