/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Store } from "@glimmer/common/store";
import { getConnection } from "./connection";

export interface PhotonState {
    connected: boolean;
    feeders?: Record<string, FeederState>;
}

export interface FeederState {
    address: number;
    present: boolean;
    uuid?: string;
    initialized: boolean;
    protocol_version?: number;
    feeding: boolean;
    distance_fed: number;
}

export class PhotonStore extends Store<PhotonState> {
    constructor() {
        super();
        this.state = { connected: false };
    }

    private get connection() {
        return getConnection();
    }

    public async initialize() {
        // Subscribe to state changes
        this.connection.subscribe<[Partial<PhotonState>]>("event.photon.state", ([state]) => {
            this.state = { connected: true, ...state };
        });
        // Request initial state
        await this.status();
    }

    public async status(): Promise<PhotonState | null> {
        // Note: calling photon.status() triggers an "event.photon.state" notification from the server,
        // so there's no need for us to update the state here.
        return await this.connection.call("photon.status");
    }

    public async getUuid(addr: number): Promise<string | null> {
        return await this.connection.call("photon.get_uuid", [addr]);
    }

    public async scan(start: number, end: number): Promise<Record<number, string>> {
        return await this.connection.call("photon.scan", [start, end]);
    }

    public async getProtocolVersion(addr: number): Promise<number | null> {
        return await this.connection.call("photon.get_protocol_version", [addr]);
    }

    public async initializeFeeder(addr: number, uuid: string): Promise<void> {
        return await this.connection.call("photon.initialize", [addr, uuid]);
    }

    public async identify(uuid: string): Promise<void> {
        return await this.connection.call("photon.identify", [uuid]);
    }

    public async getAddress(uuid: string): Promise<number> {
        return await this.connection.call("photon.get_address", [uuid]);
    }

    public async findUninitialized(): Promise<string | null> {
        return await this.connection.call("photon.find_uninitialized", []);
    }

    public async programFloorAddress(uuid: string, addr: number): Promise<void> {
        return await this.connection.call("photon.program_floor_address", [uuid, addr]);
    }

    public async feed(addr: number, distance: number): Promise<number> {
        return await this.connection.call("photon.feed", [addr, distance]);
    }

    public async feedStatus(addr: number): Promise<boolean> {
        return await this.connection.call("photon.feed_status", [addr]);
    }
}

export const photonStore = new PhotonStore();

export function makeExampleState(): PhotonState {
    const feeders: Record<string, FeederState> = {};

    for (let i = 1; i < 51; i++) {
        feeders[`${i}`] = {
            address: i,
            uuid: `AABBCCDDEEAABBCCDD${i}`,
            present: i % 2 == 0,
            initialized: i % 4 == 0,
            feeding: false,
            distance_fed: 0,
        };
    }

    return {
        connected: true,
        feeders: feeders,
    };
}
