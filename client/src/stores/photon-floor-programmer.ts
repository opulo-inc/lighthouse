/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { CallError, type IConnection } from "@glimmer/common/jsonrpc";
import { create } from "@glimmer/common/yrsa";
import { getConnection } from "./connection";

type FloorProgrammerState = {
    searching: boolean;
    programming: boolean;
    foundUuid: string | null;
    result: string | null;
    error: string | null;
};

export type FloorProgrammerActions = {
    startSearch: () => Promise<string | null>;
    saveAddress: (addr: number) => Promise<boolean>;
};

export type FloorProgrammerStoreState = FloorProgrammerState & FloorProgrammerActions;

export const floorProgrammerStore = create<FloorProgrammerStoreState>(({ get, set, getInitial }) => {
    const call = <T>(...args: Parameters<IConnection["call"]>) => getConnection().call<T>(...args);

    const findUninitialized = async (): Promise<string | null> => await call("photon.find_uninitialized", []);
    const programFloorAddress = async (uuid: string, addr: number) =>
        await call("photon.program_floor_address", [uuid, addr]);

    return {
        searching: false,
        programming: false,
        foundUuid: null,
        result: null,
        error: null,
        startSearch: async () => {
            set({ ...getInitial(), searching: true });
            try {
                const foundUuid = await findUninitialized();
                set({ foundUuid, error: foundUuid ? null : "No feeder found" });
                return foundUuid;
            } finally {
                set({ searching: false });
            }
        },
        saveAddress: async (addr) => {
            const { foundUuid } = get();
            if (!foundUuid) {
                return false;
            }

            set({ programming: true });

            try {
                await programFloorAddress(foundUuid, addr);
                set({ result: `Programmed floor ${addr}`, error: null });
            } catch (err) {
                if (err instanceof CallError) {
                    set({ result: `Failed to program floor ${addr}`, error: err.message });
                } else {
                    throw err;
                }
            } finally {
                set({ programming: false });
            }

            return true;
        },
    };
});
