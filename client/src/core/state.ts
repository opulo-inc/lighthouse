/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { ConnectionState } from "../base/jsonrpc/connection";
import type { SystemInfo } from "./rpc/host";
import type { MachineState } from "./rpc/machine";

export type GlimmerHostConnectionState = {
    state: ConnectionState;
    url?: string;
    error?: string | undefined;
};

export type GlimmerMachineState = MachineState | { connected: false; error?: string | undefined };

export class GlimmerState {
    connection: GlimmerHostConnectionState = {
        state: "none",
    };

    get connected(): boolean {
        return this.connection.state == "ready";
    }

    systemInfo?: SystemInfo;
    machine: GlimmerMachineState = {
        connected: false,
    };
}
