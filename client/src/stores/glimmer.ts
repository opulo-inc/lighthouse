/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { type IConnection } from "@glimmer/common/jsonrpc";
import { connectionStore, defaultMakeConnection, setConnection } from "./connection";
import { hostStore } from "./host";
import { machineStore } from "./machine";
import { photonStore } from "./photon";
import { projectStore } from "./project";
import { rootStore } from "./root";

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
    constructor(protected readonly options?: GlimmerOptions) {}

    public async initialize() {
        const makeConnection = this.options?.makeConnection ?? defaultMakeConnection;
        const connection: IConnection = makeConnection();

        setConnection(connection);
        connectionStore.initialize();

        await connection.connect();

        // Initialize sub-stores
        await hostStore.initialize();
        await projectStore.initialize();
        await machineStore.initialize();
        await photonStore.initialize();
        rootStore.initialize();
    }
}
