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

export type MachineSettings = {
    serial_port: string;
    velocity: number;
    acceleration: number;
    limits: Location3d;
    park_location: Location3d;
    homing_fiducial_location: Location3d;
    nozzle_offset: Location3d;
};

export type SettingsState = {
    machine: MachineSettings;
};

export type SettingsActions = {
    getSettings: () => Promise<SettingsState>;
};

export type SettingsStoreState = SettingsState & SettingsActions;

export const SettingsState = create<SettingsStoreState>(({ get, set }) => {
    // When the client connects to the host successfully, set up our RPC event listener and request the status.
    subscribeOnConnect<[SettingsState]>(
        "event.settings.state",
        ([state]) => {
            set(state);
        },
        () => {
            void get().getSettings();
        },
    );

    return {
        machine: {
            serial_port: "",
            velocity: 100,
            acceleration: 500,
            limits: { x: "100", y: "100", z: "60" },
            park_location: { x: "0", y: "0", z: "0" },
            homing_fiducial_location: { x: "0", y: "0", z: "0" },
            nozzle_offset: { x: "0", y: "0", z: "0" },
        },
        /* Actions */
        getSettings: async () => await connectionCall<SettingsState>("settings.get"),
    };
});
