/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";
import { connectionCall, subscribeOnConnect } from "./connection";
import * as gcodeio from "./gcodeio";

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

export type PhotonIOState = {
    connected: boolean;
    scanning: boolean;
    selectedAddr: number | null;
    feeders: Record<number, FeederState>;
};

export type PhotonIOActions = {
    initialize: () => void;
    getState: () => Promise<PhotonIOState>;
    scan: (startAddr: number, endAddr: number) => Promise<ScanResult>;
    identify: (uuid: string) => Promise<void>;
    getUuid: (addr: number) => Promise<string | null>;
    getAddress: (uuid: string) => Promise<number | null>;
    getProtocolVersion: (addr: number) => Promise<number | null>;
    initializeFeeder: (addr: number, uuid: string) => Promise<void>;
    feed: (addr: number, distance: number) => Promise<number>;
    getFeedStatus: (addr: number) => Promise<boolean>;
    setSelected: (addr: number) => void;
    getSelected: () => FeederState | null;
};

export type PhotonIOStore = PhotonIOState & PhotonIOActions;

export const photonioStore = create<PhotonIOStore>(({ get, set }) => {
    // React to changes in the machine's connection state and reflect it here.
    gcodeio.selectConnected.subscribe((connected) => set({ connected }));

    return {
        connected: false,
        scanning: false,
        selectedAddr: null,
        feeders: {},

        // Actions
        initialize: () => {
            // When the client connects to the host successfully, set up our RPC event listener and request the state.
            subscribeOnConnect<[PhotonIOState]>(
                "photonio.on_state_changed",
                ([state]) => {
                    set(state);
                },
                async () => {
                    await get().getState();
                },
            );
        },
        getState: async (): Promise<PhotonIOState> => {
            set(await connectionCall<PhotonIOState>("photonio.get_state"));
            return get();
        },
        scan: async (startAddr, endAddr) => {
            set({ scanning: true });
            try {
                return await connectionCall<ScanResult>("photonio.scan", [startAddr, endAddr]);
            } finally {
                set({ scanning: false });
            }
        },
        identify: async (uuid) => await connectionCall("photonio.identify", [uuid]),
        getUuid: async (addr) => await connectionCall("photonio.get_uuid", [addr]),
        getAddress: async (uuid) => await connectionCall("photoio.get_address", [uuid]),
        getProtocolVersion: async (addr) => await connectionCall("photonio.get_protocol_version", [addr]),
        initializeFeeder: async (addr, uuid) => await connectionCall("photonio.initialize", [addr, uuid]),
        feed: async (addr, distance) => await connectionCall("photonio.feed", [addr, distance]),
        getFeedStatus: async (addr: number) => await connectionCall("photonio.feed_status", [addr]),
        setSelected: (addr) => set({ selectedAddr: addr }),
        getSelected: () => {
            const { feeders, selectedAddr } = get();
            return (selectedAddr ? feeders[selectedAddr] : null) ?? null;
        },
    };
});

/* Helpers */

export function makeExampleState(): PhotonIOState {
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
        connected: true,
        scanning: false,
        selectedAddr: null,
        feeders: feeders,
    };
}
