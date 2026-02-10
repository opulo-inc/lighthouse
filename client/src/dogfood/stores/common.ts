/*
 * Copyright (c) 2026 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { RequestParams } from "@glimmer/common/jsonrpc";
import { create, type IStore } from "@glimmer/common/yrsa/store";
import { connectionCall, subscribeOnConnect } from "@glimmer/stores/connection";

import * as PromisesStore from "./promises";

export type Call = <T>(method: string, params?: RequestParams) => PromiseLike<T>;

/**
 * A helper to create an Yrsa store that syncs a resource on the host via RPC.
 */
export const createHostStore = <T extends object>(
    name: string,
    initial: T,
    options: { debug: boolean } = { debug: false },
): { store: IStore<T>; promises: PromisesStore.Store; call: Call } => {
    const { store: promises, track } = PromisesStore.create();

    const call = async <T>(method: string, params?: RequestParams) => {
        return await track(connectionCall<T>(`${name}.${method}`, params));
    };

    const store = create<T>(({ get, set }) => {
        subscribeToStateChanges<T>(name, set, () => call("get"), options.debug);
        return initial;
    });

    return { store, promises, call };
};

const subscribeToStateChanges = <T>(
    name: string,
    onEvent: (value: T) => void,
    getInitial: (() => Promise<T>) | null,
    debug: boolean = false,
) => {
    return subscribeOnConnect<[T]>(
        name,
        ([value]) => {
            if (debug) {
                console.debug(`update ${name}:`, value);
            }
            onEvent(value);
        },
        async () => {
            if (getInitial == null) {
                return;
            }
            const initial = await getInitial();
            if (debug) {
                console.debug(`initial ${name}:`, initial);
            }
            onEvent(initial);
        },
    );
};
