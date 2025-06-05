/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";
import { connectionCall, subscribeOnConnect } from "./connection";

export type PNPState = {
    connected: boolean;
    homed: boolean;
    xy_calibrated: boolean;
    xy_offset: [number, number];
    machine_position: [number, number];
    head_position: [number, number];
    nozzles: Record<string, NozzleState>;
};

export type NozzleState = {
    position: [number, number, number];
    rotation: number;
    has_part: boolean;
};

export type PNPActions = {
    initialize: () => void;
    getState: () => Promise<PNPState>;
    uncalibratedMove: (x: number, y: number, safe_z?: boolean) => Promise<[number, number]>;
    move: (x: number, y: number, safe_z?: boolean) => Promise<[number, number]>;
    moveNozzle: (nozzle: string, x: number, y: number, safe_z?: boolean) => Promise<[number, number]>;
    moveNozzleZ: (nozzle: string, z: number) => Promise<number>;
    rotateNozzle: (nozzle: string, angle: number) => Promise<number>;
    home: () => Promise<void>;
    calibrateXY: () => Promise<[number, number]>;
    pick: (nozzle: string, x: number, y: number, z: number) => Promise<void>;
    place: (nozzle: string, x: number, y: number, z: number, rotation: number) => Promise<void>;
    discard: (nozzle: string) => Promise<void>;
};

export const pnpStore = create<PNPState & PNPActions>(({ get, set }) => {
    return {
        connected: false,
        homed: false,
        xy_calibrated: false,
        xy_offset: [0, 0] as [number, number],
        machine_position: [0, 0] as [number, number],
        head_position: [0, 0] as [number, number],
        nozzles: {
            left: {
                position: [0, 0, 0] as [number, number, number],
                rotation: 0,
                has_part: false,
            },
            right: {
                position: [0, 0, 0] as [number, number, number],
                rotation: 0,
                has_part: false,
            },
        },
        initialize: () => {
            // When the client connects to the host successfully, set up our RPC event listener and request the state.
            subscribeOnConnect<[PNPState]>(
                "pnp.on_state_changed",
                ([state]) => {
                    set(state);
                },
                async () => {
                    await get().getState();
                },
            );
        },
        getState: async (): Promise<PNPState> => {
            set(await connectionCall<PNPState>("pnp.get_state"));
            return get();
        },
        uncalibratedMove: async (x, y, safe_z?) => {
            return await connectionCall<[number, number]>("pnp.uncalibrated_move", { x, y, safe_z });
        },
        move: async (x, y, safe_z?) => {
            return await connectionCall<[number, number]>("pnp.move", { x, y, safe_z });
        },
        moveNozzle: async (nozzle, x, y, safe_z?) => {
            return await connectionCall<[number, number]>("pnp.move", { nozzle, x, y, safe_z });
        },
        moveNozzleZ: async (nozzle, z) => {
            return await connectionCall<number>("pnp.move", { nozzle, z });
        },
        rotateNozzle: async (nozzle, angle) => {
            return await connectionCall<number>("pnp.rotate_nozzle", { nozzle, angle });
        },
        home: async () => {
            return await connectionCall<void>("pnp.home");
        },
        calibrateXY: async () => {
            return await connectionCall<[number, number]>("pnp.calibrate_xy");
        },
        pick: async (nozzle, x, y, z) => {
            return await connectionCall<void>("pnp.pick", { nozzle, x, y, z });
        },
        place: async (nozzle, x, y, z, rotation) => {
            return await connectionCall<void>("pnp.place", { nozzle, x, y, z, rotation });
        },
        discard: async (nozzle) => {
            return await connectionCall<void>("pnp.discard", { nozzle });
        },
    };
});
