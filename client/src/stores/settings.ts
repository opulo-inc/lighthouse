/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";
import { connectionCall, subscribeOnConnect } from "./connection";

export interface Location3d {
    x: string;
    y: string;
    z: string;
}

export type MachineIOSettings = {
    port: string | null;
};

export type MotionSettings = {
    velocity: number;
    acceleration: number;
    limits: Location3d;
    park_location: Location3d;
    homing_fiducial_location: Location3d;
    nozzle_offset: Location3d;
};

export type SettingsState = {
    sections: {
        machineio: MachineIOSettings;
        motion: MotionSettings;
    };
};

export type SettingsActions = {
    getSettings: () => Promise<SettingsState>;
    setSettings: (settings: SettingsState) => Promise<void>;
};

export type SettingsStore = SettingsState & SettingsActions;

export const settingsStore = create<SettingsStore>(({ get, set }) => {
    const patchSettings = (state: SettingsState) => {
        // TODO: Temporary patch until we get motion settings on the host side.
        state.sections = { ...get().sections, ...state.sections };
        set(state);
    };

    // When the client connects to the host successfully, set up our RPC event listener and request the status.
    subscribeOnConnect<[SettingsState]>(
        "settings.on_changed",
        ([state]) => {
            patchSettings(state);
        },
        async () => {
            await get().getSettings();
        },
    );

    return {
        sections: {
            machineio: {
                port: null,
            },
            motion: {
                serial_port: "",
                velocity: 100,
                acceleration: 500,
                limits: { x: "100", y: "100", z: "60" },
                park_location: { x: "0", y: "0", z: "0" },
                homing_fiducial_location: { x: "0", y: "0", z: "0" },
                nozzle_offset: { x: "0", y: "0", z: "0" },
            },
        },
        /* Actions */
        getSettings: async (): Promise<SettingsState> => {
            patchSettings(await connectionCall<SettingsState>("settings.get"));
            return get();
        },
        setSettings: async (settings) => await connectionCall<void>("settings.set", [settings]),
    };
});
