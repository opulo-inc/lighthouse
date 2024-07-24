/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";
import { connectionCall, subscribeOnConnect } from "./connection";
import { selectReady as selectMachineReady } from "./motion";

export interface FeederState {
    address: number;
    present: boolean;
    uuid: string | null;
    initialized: boolean;
    protocol_version: number | null;
    feeding: boolean;
    distance_fed: number;
}

type ScanResult = Record<number, string>;

export type PhotonState = {
    ready: boolean;
    scanning: boolean;
    selectedAddr: number | null;
    feeders: Record<number, FeederState>;
};

export type PhotonActions = {
    getState: () => Promise<PhotonState>;
    scan: (startAddr: number, endAddr: number) => Promise<ScanResult>;
    identify: (uuid: string) => Promise<void>;
    getUuid: (addr: number) => Promise<string | null>;
    getAddress: (uuid: string) => Promise<number | null>;
    getProtocolVersion: (addr: number) => Promise<number | null>;
    initialize: (addr: number, uuid: string) => Promise<void>;
    feed: (addr: number, distance: number) => Promise<number>;
    getFeedStatus: (addr: number) => Promise<boolean>;
    setSelected: (addr: number) => void;
    getSelected: () => FeederState | null;
};

export type PhotonStore = PhotonState & PhotonActions;

export const photonStore = create<PhotonStore>(({ get, set }) => {
    // When the client connects to the host successfully, set up our RPC event listener and request the state.
    subscribeOnConnect<[PhotonState]>(
        "photon.on_state_changed",
        ([state]) => {
            set(state);
        },
        async () => {
            await get().getState();
        },
    );

    // React to changes in the machine's connection state and reflect it here.
    selectMachineReady.subscribe(async (ready) => {
        set({ ready });
        // TODO: Is this actually needed? shouldn't on_state_changed fire?
        await get().getState();
    });

    return {
        ready: false,
        scanning: false,
        selectedAddr: null,
        feeders: {},

        // Actions

        getState: async (): Promise<PhotonState> => {
            set(await connectionCall<PhotonState>("photon.get_state"));
            return get();
        },
        scan: async (startAddr, endAddr) => {
            set({ scanning: true });
            try {
                return await connectionCall<ScanResult>("photon.scan", [startAddr, endAddr]);
            } finally {
                set({ scanning: false });
            }
        },
        identify: async (uuid) => await connectionCall("photon.identify", [uuid]),
        getUuid: async (addr) => await connectionCall("photon.get_uuid", [addr]),
        getAddress: async (uuid) => await connectionCall("photo.get_address", [uuid]),
        getProtocolVersion: async (addr) => await connectionCall("photon.get_protocol_version", [addr]),
        initialize: async (addr, uuid) => await connectionCall("photon.initialize", [addr, uuid]),
        feed: async (addr, distance) => await connectionCall("photon.feed", [addr, distance]),
        getFeedStatus: async (addr: number) => await connectionCall("photon.feed_status", [addr]),
        setSelected: (addr) => set({ selectedAddr: addr }),
        getSelected: () => {
            const { feeders, selectedAddr } = get();
            return (selectedAddr ? feeders[selectedAddr] : null) ?? null;
        },
    };
});

/* Helpers */

export function makeExampleState(): PhotonState {
    const feeders: Record<string, FeederState> = {};

    for (let i = 1; i < 51; i++) {
        feeders[i] = {
            address: i,
            uuid: `AABBCCDDEEAABBCCDD${i}`,
            present: i % 2 == 0,
            initialized: i % 4 == 0,
            feeding: false,
            distance_fed: 0,
            protocol_version: null,
        };
    }

    return {
        ready: true,
        scanning: false,
        selectedAddr: null,
        feeders: feeders,
    };
}
