/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { IDisposable } from "@glimmer/common/disposable";
import { CallError, type IConnection } from "@glimmer/common/jsonrpc";
import { create } from "@glimmer/common/yrsa";
import { getConnection, selectConnectionReady } from "./connection";

export interface ControllerState {
    axes: Record<string, AxisState>;
    firmware_info: string;
    debug_info: string;
    movement_enabled: boolean;
    pumps: Record<string, boolean>;
    valves: Record<string, boolean>;
    lights: Record<string, LightRGBA>;
    pressures: Record<string, number>;
}

export interface AxisState {
    position: string;
    reported_position: string;
    kind: "linear" | "rotational";
    homed: boolean;
}

export type LightRGBA = [number, number, number, number];

export type PositionReport = Record<string, number>;

export type MachineState = {
    connected: boolean;
    port: string | null;
    error: string | null;
    controller: ControllerState | null;
};

export type MachineActions = {
    connect: (port: string) => Promise<boolean>;
    getStatus: () => Promise<MachineState>;
    getFirmwareInfo: () => Promise<string>;
    getDebugInfo: () => Promise<string>;
    runGCode: (command: string) => Promise<string>;
    home: (axes?: { x?: boolean; y?: boolean; z?: boolean }) => Promise<void>;
    move: (axes: { x?: number; y?: number; z?: number; a?: number; b?: number }) => Promise<void>;
    finishMoves: () => Promise<void>;
    getPosition: () => Promise<PositionReport>;
    enableMovement: () => Promise<void>;
    disableMovement: () => Promise<void>;
    enablePump: (which: string) => Promise<void>;
    disablePump: (which: string) => Promise<void>;
    enableValve: (which: string) => Promise<void>;
    disableValve: (which: string) => Promise<void>;
    getPressure: (which: string) => Promise<number>;
    setLight: (which: string, color: LightRGBA) => Promise<void>;
};

export type MachineStoreState = MachineState & MachineActions;

export const machineStore = create<MachineStoreState>(({ get, set }) => {
    const call = <T>(...args: Parameters<IConnection["call"]>) => getConnection().call<T>(...args);
    let disconnect: IDisposable | null = null;

    // When the client connects to the host successfully, set up our RPC event listener and request the status.
    selectConnectionReady.subscribe((state, previous) => {
        if (!state || previous === state) {
            return;
        }

        disconnect?.dispose();
        disconnect = getConnection().subscribe<[MachineState]>("event.machine.state", ([state]) => {
            set(state);
        });

        void get().getStatus();
    });

    return {
        connected: false,
        port: null,
        error: null,
        controller: null,

        // Actions
        // Note: many of the RPC methods will cause the server to send an event.machine.state notification
        // so there's typically no need to call set() after call(), since the event listener above will call set().

        connect: async (port) => {
            set({ connected: false, error: null });
            try {
                await call("machine.connect", [port]);
                return true;
            } catch (err) {
                if (err instanceof CallError) {
                    set({ connected: false, error: err.message });
                    return false;
                } else {
                    throw err;
                }
            }
        },
        getStatus: async () => await call<MachineState>("machine.status"),
        getFirmwareInfo: async () => await call("machine.firmware_info"),
        getDebugInfo: async () => await call("machine.debug_info"),
        runGCode: async (command) => await call("machine.gcode", [command]),
        home: async (axes = {}) => await call("machine.home", axes),
        move: async (axes = {}) => await call("machine.move", axes),
        finishMoves: async () => await call("machine.finish_moves"),
        getPosition: async () => await call("machine.position"),
        enableMovement: async () => await call("machine.enable_movement"),
        disableMovement: async () => await call("machine.disable_movement"),
        enablePump: async (which) => await call("machine.enable_pump", [which]),
        disablePump: async (which) => await call("machine.disable_pump", [which]),
        enableValve: async (which) => await call("machine.enable_valve", [which]),
        disableValve: async (which) => await call("machine.disable_valve", [which]),
        getPressure: async (which) => await call("machine.pressure", [which]),
        setLight: async (which, color = [255, 255, 255, 255]) => await call("machine.set_light", [which, color]),
    };
});

export const selectConnected = machineStore.select(({ connected }) => connected);

export function makeExampleState(): MachineState {
    return {
        connected: true,
        error: null,
        port: "example",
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
            pumps: { left: true, right: false },
            valves: { left: false, right: true },
            lights: { top: [255, 0, 0, 255], bottom: [0, 0, 255, 255] },
            pressures: { left: 123, right: 356 },
        },
    };
}
