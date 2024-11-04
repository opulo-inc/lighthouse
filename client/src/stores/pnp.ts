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
    xy_offset: [number, number] | undefined;
};

export type PNPActions = {
    getState: () => Promise<PNPState>;
};

export const pnpStore = create<PNPState & PNPActions>(({ get, set }) => {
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

    return {
        connected: false,
        homed: false,
        xy_calibrated: false,
        xy_offset: [0, 0],
        getState: async (): Promise<PNPState> => {
            set(await connectionCall<PNPState>("pnp.get_state"));
            return get();
        },
    };
});
