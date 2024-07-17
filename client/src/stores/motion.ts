/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { CallError } from "@glimmer/common/jsonrpc";
import { create } from "@glimmer/common/yrsa";
import { connectionCall, subscribeOnConnect } from "./connection";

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

export type MotionState = {
    ready: boolean;
    controller: ControllerState | null;
    // TODO: This isn't part of the server-sent state, so it should maybe? probably? go somewhere else?
    error: string | null;
};

export type MotionActions = {
    connect: (port: string) => Promise<boolean>;
    getStatus: () => Promise<MotionState>;
    getFirmwareInfo: () => Promise<string>;
    getDebugInfo: () => Promise<string>;
    sendGCode: (command: string) => Promise<string>;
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

export type MotionStore = MotionState & MotionActions;

export const motionStore = create<MotionStore>(({ get, set }) => {
    // When the client connects to the host successfully, set up our RPC event listener and request the status.
    subscribeOnConnect<[MotionState]>(
        "event.machine.state",
        ([state]) => {
            set(state);
        },
        () => {
            void get().getStatus();
        },
    );

    return {
        ready: false,
        port: null,
        error: null,
        controller: null,

        // Actions
        // Note: many of the RPC methods will cause the server to send an event.machine.state notification
        // so there's typically no need to call set() after call(), since the event listener above will call set().

        connect: async (port) => {
            set({ ready: false, error: null });
            try {
                await connectionCall("gcodeio.connect", [port]);
                return true;
            } catch (err) {
                if (err instanceof CallError) {
                    set({ ready: false, error: err.message });
                    return false;
                } else {
                    throw err;
                }
            }
        },
        getStatus: async () => await connectionCall<MotionState>("motion.status"),
        getFirmwareInfo: async () => await connectionCall("motion.firmware_info"),
        getDebugInfo: async () => await connectionCall("motion.debug_info"),
        // TODO: Remove this, move it to its own store
        sendGCode: async (command) => await connectionCall("gcodeio.send", [command]),
        home: async (axes = {}) => await connectionCall("motion.home", axes),
        move: async (axes = {}) => await connectionCall("motion.move", axes),
        finishMoves: async () => await connectionCall("motion.finish_moves"),
        getPosition: async () => await connectionCall("motion.position"),
        enableMovement: async () => await connectionCall("motion.enable_movement"),
        disableMovement: async () => await connectionCall("motion.disable_movement"),
        enablePump: async (which) => await connectionCall("motion.enable_pump", [which]),
        disablePump: async (which) => await connectionCall("motion.disable_pump", [which]),
        enableValve: async (which) => await connectionCall("motion.enable_valve", [which]),
        disableValve: async (which) => await connectionCall("motion.disable_valve", [which]),
        getPressure: async (which) => await connectionCall("motion.pressure", [which]),
        setLight: async (which, color = [255, 255, 255, 255]) =>
            await connectionCall("machine.set_light", [which, color]),
    };
});

/* Helpers */

export const selectReady = motionStore.select(({ ready }) => ready);

export function makeExampleState(): MotionState {
    return {
        ready: true,
        error: null,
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
