/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Emitter } from "../base/events";
import { CallError, Connection, type ConnectionState } from "../base/jsonrpc/connection";
import type { SystemInfo } from "./rpc/host";
import type { MachineStatus } from "./rpc/machine";
import { GlimmerRPC, defaultMakeConnection } from "./rpc/rpc";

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
        const makeConnection = this.options?.makeConnection ?? defaultMakeConnection;
        const connection: Connection = makeConnection();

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

        // Get initial state.
        this.setState({
            systemInfo: await this.rpc.host.systemInfo(),
            machineStatus: await this.rpc.machine.status(),
        });

        // Subscribe to state changes.
        this.rpc.connection.subscribe("event.machine.state", (n) => {
            this.setState({
                // TODO: Create a generically typed version of subscribe so we can avoid
                // type subversion.
                // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
                machineStatus: (n.params as Array<MachineStatus>)[0]!,
            });
        });
    }

    public get connected() {
        return this.rpc.connection.connected;
    }

    public setState(state: Partial<GlimmerState>) {
        Object.assign(this.state, state);
        this._onStateChange.fire([this.state, new Set(Object.keys(state))]);
    }

    async connectToPort(port: string) {
        try {
            await this.rpc.machine.connect(port);
            this.setState({
                machineStatus: await this.rpc.machine.status(),
            });
        } catch (err) {
            if (err instanceof CallError) {
                this.setState({
                    machineStatus: { connected: false, error: err },
                });
            } else {
                throw err;
            }
        }
    }
}

export type GlimmerHostConnectionState = {
    status: ConnectionState;
    url?: string;
    error?: string | undefined;
};

export type GlimmerMachineStatus = MachineStatus | { connected: false; error?: Error };

export class GlimmerState {
    connection: GlimmerHostConnectionState = {
        status: "none",
    };
    systemInfo?: SystemInfo;
    machineStatus: GlimmerMachineStatus = {
        connected: false,
    };
}

export type GlimmerOptions = {
    makeConnection: () => Connection;
};
