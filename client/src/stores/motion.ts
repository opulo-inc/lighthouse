/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";
import { connectionCall, subscribeOnConnect } from "./connection";
import * as gcodeio from "./gcodeio";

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
    position: number;
    reported_position: number;
    kind: "linear" | "rotational";
    homed: boolean;
    virtual: boolean;
}

export type LightRGBA = [number, number, number, number];

export type PositionReport = Record<string, number>;

export interface MotionState extends ControllerState {
    connected: boolean;
}

export type MotionActions = {
    getState: () => Promise<MotionState>;
    readFirmwareInfo: () => Promise<string>;
    readDebugInfo: () => Promise<string>;
    home: (axes?: { x?: boolean; y?: boolean; z?: boolean }) => Promise<void>;
    move: (axes: { x?: number; y?: number; z?: number; a?: number; b?: number }) => Promise<void>;
    finishMoves: () => Promise<void>;
    readPosition: () => Promise<PositionReport>;
    enableMovement: () => Promise<void>;
    disableMovement: () => Promise<void>;
    enablePump: (which: string) => Promise<void>;
    disablePump: (which: string) => Promise<void>;
    enableValve: (which: string) => Promise<void>;
    disableValve: (which: string) => Promise<void>;
    readPressure: (which: string) => Promise<number>;
    setLight: (which: string, color: LightRGBA) => Promise<void>;
};

export type MotionStore = MotionState & MotionActions;

export const motionStore = create<MotionStore>(({ get, set }) => {
    // When the client connects to the host successfully, set up our RPC event listener and request the state.
    subscribeOnConnect<[MotionState]>(
        "motion.on_state_changed",
        ([state]) => {
            set(state);
        },
        async () => {
            await get().getState();
        },
    );

    // When gcodeio's connection state changes, update it here, too. This lets users of this store not have to also
    // use the gcodeioStore to get connectivity info.
    gcodeio.selectConnected.subscribe((connected) => set({ connected }));

    return {
        connected: false,
        axes: {},
        firmware_info: "",
        debug_info: "",
        movement_enabled: false,
        pumps: {},
        valves: {},
        lights: {},
        pressures: {},

        // Actions
        // Note: many of the RPC methods will cause the server to send a `motion.on_stage_changed` notification
        // so there's typically no need to call set() after call(), since the event listener above will call set().
        getState: async (): Promise<MotionState> => {
            set(await connectionCall<MotionState>("motion.get_state"));
            return get();
        },
        readFirmwareInfo: async () => await connectionCall("motion.read_firmware_info"),
        readDebugInfo: async () => await connectionCall("motion.read_debug_info"),
        home: async (axes = {}) => await connectionCall("motion.home", { axes: Object.keys(axes) }),
        move: async (axes = {}) => await connectionCall("motion.move", { axes: axes }),
        finishMoves: async () => await connectionCall("motion.finish_moves"),
        readPosition: async () => await connectionCall("motion.read_position"),
        enableMovement: async () => await connectionCall("motion.enable_movement"),
        disableMovement: async () => await connectionCall("motion.disable_movement"),
        enablePump: async (which) => await connectionCall("motion.enable_pump", [which]),
        disablePump: async (which) => await connectionCall("motion.disable_pump", [which]),
        enableValve: async (which) => await connectionCall("motion.enable_valve", [which]),
        disableValve: async (which) => await connectionCall("motion.disable_valve", [which]),
        readPressure: async (which) => await connectionCall("motion.read_pressure", [which]),
        setLight: async (which, color = [255, 255, 255, 255]) =>
            await connectionCall("motion.set_light", [which, color]),
    } satisfies MotionStore;
});

/* Helpers */

export const selectConnected = motionStore.select(({ connected }) => connected);

export function makeExampleState(): MotionState {
    return {
        connected: true,
        axes: {
            x: { position: 100, reported_position: 0, homed: false, kind: "linear", virtual: false },
            y: { position: 200, reported_position: 0, homed: false, kind: "linear", virtual: false },
            z: { position: 50, reported_position: 0, homed: false, kind: "linear", virtual: false },
            a: { position: 180, reported_position: 0, homed: false, kind: "rotational", virtual: false },
            b: { position: -180, reported_position: 0, homed: false, kind: "rotational", virtual: false },
            z_left: { position: 50, reported_position: 0, homed: false, kind: "linear", virtual: true },
            z_right: { position: 50, reported_position: 0, homed: false, kind: "linear", virtual: true },
            r_left: { position: 180, reported_position: 0, homed: false, kind: "rotational", virtual: true },
            r_right: { position: -180, reported_position: 0, homed: false, kind: "rotational", virtual: true },
        },
        firmware_info: "Example firmware",
        debug_info: "",
        movement_enabled: true,
        pumps: { left: true, right: false },
        valves: { left: false, right: true },
        lights: { top: [255, 0, 0, 255], bottom: [0, 0, 255, 255] },
        pressures: { left: 123, right: 356 },
    };
}
