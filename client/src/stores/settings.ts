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

export type SettingsSection = Record<string, unknown>;

export type SettingsSections = {
    machineio: MachineIOSettings;
    motion: MotionSettings;
    [key: string]: SettingsSection;
};

export type SettingsState = {
    sections: SettingsSections;
};

export type SettingsActions = {
    getAllSections: () => Promise<SettingsSections>;
    getSection: <T = SettingsSection>(name: string) => Promise<T>;
    setSection: (name: string, section: SettingsSection) => Promise<SettingsSection>;
};

export type SettingsStore = SettingsState & SettingsActions;

export const settingsStore = create<SettingsStore>(({ get, set }) => {
    const mergeSections = (sections: SettingsSections) => {
        // TODO: This may not be needed once the server side has all the defaults for the settings.
        const dst = { ...get().sections, ...sections };
        set({ sections: dst });
        return dst;
    };

    // When the client connects to the host successfully, set up our RPC event listener and request the status.
    subscribeOnConnect<[SettingsState]>(
        "settings.on_changed",
        ([state]) => {
            mergeSections(state.sections);
        },
        async () => {
            await get().getAllSections();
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
        getAllSections: async (): Promise<SettingsSections> => {
            return mergeSections(await connectionCall<SettingsSections>("settings.get"));
        },
        getSection: async <T = SettingsSection>(section: string) =>
            await connectionCall<T>("settings.get_section", [section]),
        setSection: async (name, section) =>
            await connectionCall<SettingsSection>("settings.set_section", { name, section }),
    };
});
