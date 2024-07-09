/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { IDisposable } from "@glimmer/common/disposable";
import type { IConnection } from "@glimmer/common/jsonrpc";
import { create } from "@glimmer/common/yrsa";
import { getConnection, selectConnectionReady } from "./connection";
import { selectConnected as selectMachineConnected } from "./machine";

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
    connected: boolean;
    scanning: boolean;
    selectedAddr: number | null;
    feeders: Record<number, FeederState>;
};

export type PhotonActions = {
    getStatus: () => Promise<PhotonState>;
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

export type PhotonStoreState = PhotonState & PhotonActions;

export const photonStore = create<PhotonStoreState>(({ get, set }) => {
    const call = <T>(...args: Parameters<IConnection["call"]>) => getConnection().call<T>(...args);
    let disconnect: IDisposable | null = null;

    // When the client connects to the host successfully, set up our RPC event listener and request the status.
    selectConnectionReady.subscribe((state, previous) => {
        if (!state || previous === state) {
            return;
        }
        disconnect?.dispose();
        disconnect = getConnection().subscribe<[PhotonState]>("event.photon.state", ([state]) => {
            set(state);
            console.log("state changed", state.feeders);
        });
        void get().getStatus();
    });

    // React to changes in the machine's connection state and reflect it here.
    selectMachineConnected.subscribe((connected) => {
        set({ connected });
    });

    return {
        connected: false,
        scanning: false,
        selectedAddr: null,
        feeders: {},

        // Actions

        getStatus: async () => await call("photon.status"),
        scan: async (startAddr, endAddr) => {
            set({ scanning: true });
            try {
                return await call<ScanResult>("photon.scan", [startAddr, endAddr]);
            } finally {
                set({ scanning: false });
            }
        },
        identify: async (uuid) => await call("photon.identify", [uuid]),
        getUuid: async (addr) => await call("photon.get_uuid", [addr]),
        getAddress: async (uuid) => await call("photo.get_address", [uuid]),
        getProtocolVersion: async (addr) => await call("photon.get_protocol_version", [addr]),
        initialize: async (addr, uuid) => await call("photon.initialize", [addr, uuid]),
        feed: async (addr, distance) => await call("photon.feed", [addr, distance]),
        getFeedStatus: async (addr: number) => await call("photon.feed_status", [addr]),
        setSelected: (addr) => set({ selectedAddr: addr }),
        getSelected: () => {
            const { feeders, selectedAddr } = get();
            return (selectedAddr ? feeders[selectedAddr] : null) ?? null;
        },
    };
});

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
        connected: true,
        scanning: false,
        selectedAddr: null,
        feeders: feeders,
    };
}
