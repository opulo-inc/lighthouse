/*
 * Copyright (c) 2026 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { RequestParams } from "@glimmer/common/jsonrpc";
import * as yrsa from "@glimmer/common/yrsa";

import * as PromisesStore from "./promise-tracker";
import * as GlobalQueryAndMutate from "./query-and-mutate";
import { subscribe } from "./subscribe";

export type Call = <T>(method: string, params?: RequestParams) => Promise<T>;

export type Store<T> = {
    store: yrsa.IStore<T>;
    query: Call;
    isQuerying: yrsa.ISelector<boolean>;
    mutate: Call;
    isMutating: yrsa.ISelector<boolean>;
    /** True if mutating or querying */
    isPending: yrsa.ISelector<boolean>;
    /** True if querying, mutating, or if the host has indicated that it's running a blocking RPC */
    isBusy: yrsa.ISelector<boolean>;
};

/**
 * Creates an Yrsa store for a host-side RPC controller.
 *
 * The store will automatically subscribe to updates from the host and update its state accordingly, and provides
 * `query` and `mutate` methods for making RPC calls to the host, with tracking of outstanding calls.
 *
 */
export const create = <T extends object>(
    name: string,
    initial: T,
    options: { debug: boolean } = { debug: false },
): Store<T> => {
    const queries = PromisesStore.create();
    const mutations = PromisesStore.create();

    const query = createTrackedCall(name, queries.track, GlobalQueryAndMutate.query);
    const mutate = createTrackedCall(name, mutations.track, GlobalQueryAndMutate.mutate);

    const store = yrsa.create<T>(({ set }) => {
        subscribe<T | null>(`${name}.changed`, (v) => set(v ?? initial), options.debug);
        return initial;
    });

    const isQuerying = queries.store.leaves.busy();
    const isMutating = mutations.store.leaves.busy();
    const isPending = yrsa.computed([isQuerying, isMutating], ([q, m]) => q || m);

    return {
        store,
        query,
        mutate,
        isQuerying,
        isMutating,
        isPending,
        isBusy: GlobalQueryAndMutate.isBusy,
    };
};

const createTrackedCall = (prefix: string, track: PromisesStore.Track, next: Call): Call => {
    return async <T>(method: string, params?: RequestParams) => {
        return await track(next<T>(`${prefix}.${method}`, params));
    };
};
