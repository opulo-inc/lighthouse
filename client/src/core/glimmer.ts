/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Emitter } from "../base/events";
import { CallError, type IConnection } from "../base/jsonrpc";
import type { MachineState } from "./rpc/machine";
import { GlimmerRPC, defaultMakeConnection } from "./rpc/rpc";
import { GlimmerState } from "./state";

export type GlimmerOptions = {
    makeConnection: () => IConnection;
};

/**
 * Glimmer's core application class
 *
 * This handles all of the client application's state and functionality,
 * including communication with the host. It does *not* handle UI.
 *
 */
export class Glimmer {
    public rpc!: GlimmerRPC;

    private _state: GlimmerState = new GlimmerState();
    public get state(): GlimmerState {
        return this._state;
    }
    public set state(state: Partial<GlimmerState>) {
        Object.assign(this.state, state);
        const changed = new Set(Object.keys(state) as (keyof GlimmerState)[]);
        this._onStateChange.fire({ state: this.state, changed });
    }
    protected _onStateChange = new Emitter<{ state: GlimmerState; changed: Set<keyof GlimmerState> }>();
    public onStateChange = this._onStateChange.event;

    constructor(protected readonly options?: GlimmerOptions) {}

    public async initialize() {
        const makeConnection = this.options?.makeConnection ?? defaultMakeConnection;
        const connection: IConnection = makeConnection();

        this.rpc = new GlimmerRPC(connection);

        connection.onStateChange((state) => {
            this.state = {
                connection: {
                    url: connection.url,
                    state: state,
                    error: connection.error?.message,
                },
            };
        });

        await this.rpc.connection.connect();

        // Get initial state.
        this.state = {
            systemInfo: await this.rpc.host.systemInfo(),
            machine: await this.rpc.machine.status(),
        };

        // Subscribe to state changes.
        this.rpc.connection.subscribe("event.machine.state", (n) => {
            this.state = {
                // TODO: Create a generically typed version of subscribe so we can avoid
                // type subversion.
                // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
                machine: (n.params as Array<MachineState>)[0]!,
            };
        });
    }

    async connectToPort(port: string) {
        try {
            await this.rpc.machine.connect(port);
            this.state = {
                machine: await this.rpc.machine.status(),
            };
        } catch (err) {
            if (err instanceof CallError) {
                this.state = {
                    machine: { connected: false, error: err.message },
                };
            } else {
                throw err;
            }
        }
    }
}
