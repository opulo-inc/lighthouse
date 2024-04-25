/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { ConnectionState } from "../base/jsonrpc";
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

    systemInfo: SystemInfo | undefined;
    machine: GlimmerMachineState = {
        connected: false,
    };

    copy() {
        const state = new GlimmerState();
        state.connection = structuredClone(this.connection);
        state.systemInfo = structuredClone(this.systemInfo);
        state.machine = structuredClone(this.machine);
        return state;
    }
}

export function makeExampleState() {
    const state = new GlimmerState();
    state.connection = {
        state: "ready",
        url: "http://example.com",
    };
    state.machine = {
        connected: true,
        controller: {
            axes: {
                x: { position: "100", reported_position: "0", homed: false, kind: "linear" },
                y: { position: "200", reported_position: "0", homed: false, kind: "linear" },
                z: { position: "50", reported_position: "0", homed: false, kind: "linear" },
                a: { position: "180", reported_position: "0", homed: false, kind: "rotational" },
                b: { position: "-180", reported_position: "0", homed: false, kind: "rotational" },
            },
            firmware_info: "Example firmware",
            debug_info: "",
            movement_enabled: true,
            pumps: { left: false, right: false },
            valves: { left: false, right: false },
            lights: { top: false, bottom: false },
            pressures: { left: 0, right: 0 },
        },
    };
    return state;
}
