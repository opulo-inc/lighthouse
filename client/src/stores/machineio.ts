/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { CallError } from "@glimmer/common/jsonrpc";
import { create } from "@glimmer/common/yrsa";
import { connectionCall, subscribeOnConnect } from "./connection";

export type MachineIOState = {
    connected: boolean;
    port: string | null;
    error: string | null;
};

export type MachineIOActions = {
    connect: (port: string) => Promise<boolean>;
    getState: () => Promise<MachineIOState>;
    send: (command: string) => Promise<string>;
};

export type MachineIOStore = MachineIOState & MachineIOActions;

export const machineioStore = create<MachineIOStore>(({ get, set }) => {
    // When the client connects to the host successfully, set up our RPC event listener and request the state.
    subscribeOnConnect<[MachineIOState]>(
        "machineio.on_state_changed",
        ([state]) => {
            set(state);
        },
        async () => {
            await get().getState();
        },
    );

    return {
        connected: false,
        port: null,
        error: null,
        connect: async (port) => {
            set({ connected: false, error: null });
            try {
                await connectionCall("machineio.connect", { port });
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
        getState: async (): Promise<MachineIOState> => {
            set(await connectionCall<MachineIOState>("machineio.get_state"));
            return get();
        },
        send: async (command) => await connectionCall<string>("machineio.send", [command]),
    };
});

/* Helpers */

export const selectCollected = machineioStore.select(({ connected }) => connected);

export function makeExampleState(): MachineIOState {
    return {
        connected: true,
        port: "/dev/example",
        error: null,
    };
}
