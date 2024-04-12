/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Emitter } from "../base/events";
import { Connection, type ConnectionState } from "../base/jsonrpc/connection";
import { GlimmerRPC, defaultMakeConnection } from "./rpc";

/**
 * Glimmer's core application class
 *
 * This handles all of the client application's state and functionality,
 * including communication with the host. It does *not* handle UI.
 *
 */
export class Glimmer {
    public rpc!: GlimmerRPC;
    public state: GlimmerState = new GlimmerState();

    private _onStateChange = new Emitter<[GlimmerState, Set<string>]>();
    public onStateChange = this._onStateChange.event;

    constructor(protected readonly options?: GlimmerOptions) {}

    public async initialize() {
        const connection = (
            this.options?.makeConnection ?? defaultMakeConnection
        )();
        this.rpc = new GlimmerRPC(connection);

        connection.onStateChange((state) => {
            this.setState({
                connection: {
                    url: connection.url,
                    status: state,
                    error: connection.error?.message,
                },
            });
        });

        await this.rpc.connection.connect();

        this.setState({ systemInfo: await this.rpc.system_info() });
    }

    public get connected() {
        return this.rpc.connection.connected;
    }

    public setState(state: Partial<GlimmerState>) {
        Object.assign(this.state, state);
        this._onStateChange.fire([this.state, new Set(Object.keys(state))]);
    }
}

export class GlimmerState {
    connection: {
        status: ConnectionState;
        url?: string;
        error?: string | undefined;
    } = {
        status: "none",
    };
    systemInfo: Record<string, string> = {};
}

export type GlimmerOptions = {
    makeConnection: () => Connection;
};
