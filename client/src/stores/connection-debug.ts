/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { BoundedDeque } from "@glimmer/common/array";
import type { Request, Response } from "@glimmer/common/jsonrpc";
import { create } from "@glimmer/common/yrsa";
import { onConnect } from "./connection";

export type LogEntry = { request?: Request; response?: Response; notification?: Request };

export type ConnectionDebugStore = {
    logs: LogEntry[];
    lastHeartbeat: number | null;
};

export const connectionDebugStore = create<ConnectionDebugStore>(({ get, set }) => {
    const logs = new BoundedDeque<LogEntry>(50);

    const pushOne = (entry: LogEntry) => {
        logs.pushEnd(entry);
        set({ logs: logs.asArray() });
    };

    onConnect((conn) => {
        logs.clear();

        conn.onRequestSend((r) => {
            pushOne({ request: r });
        });
        conn.onResponseRecv((r) => {
            pushOne({ response: r });
        });
        conn.onNotification((r) => {
            pushOne({ notification: r });
        });
        conn.subscribe<{ ts: number }>("rpc.heartbeat", ({ ts }) => {
            set({ lastHeartbeat: ts });
        });
    });

    return {
        logs: [],
        lastHeartbeat: null,
    };
});
