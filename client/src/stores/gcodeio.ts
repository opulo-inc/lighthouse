/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { CallError } from "@glimmer/common/jsonrpc";
import { create } from "@glimmer/common/yrsa";
import { connectionCall, subscribeOnConnect } from "./connection";

export type GCodeIOState = {
    connected: boolean;
    port: string | null;
    error: string | null;
};

export type GCodeIOActions = {
    initialize: () => void;
    getState: () => Promise<GCodeIOState>;
    connect: (port: string) => Promise<boolean>;
    send: (command: string) => Promise<string>;
};

export type GCodeIOStore = GCodeIOState & GCodeIOActions;

export const gcodeioStore = create<GCodeIOStore>(({ get, set }) => {
    // When the client connects to the host successfully, set up our RPC event listener and request the state.

    return {
        connected: false,
        port: null,
        error: null,
        initialize: () => {
            subscribeOnConnect<[GCodeIOState]>(
                "gcodeio.on_state_changed",
                ([state]) => {
                    set(state);
                },
                async () => {
                    await get().getState();
                },
            );
        },
        connect: async (port) => {
            set({ connected: false, error: null });
            try {
                await connectionCall("gcodeio.connect", { port });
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
        getState: async (): Promise<GCodeIOState> => {
            set(await connectionCall<GCodeIOState>("gcodeio.get_state"));
            return get();
        },
        send: async (command) => await connectionCall<string>("gcodeio.send", [command]),
    };
});

/* Helpers */

export const selectConnected = gcodeioStore.select(({ connected }) => connected);

export function makeExampleState(): GCodeIOState {
    return {
        connected: true,
        port: "/dev/example",
        error: null,
    };
}
