/*
 * Copyright (c) 2026 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { RequestParams } from "@glimmer/common/jsonrpc";
import * as yrsa from "@glimmer/common/yrsa";
import { connectionCall } from "@glimmer/stores/connection";
import * as HostStore from "./host";
import * as PromisesStore from "./promises";
import { subscribe } from "./subscribe";

/** Global tracking for host-side RPC calls */
const globalQueries = PromisesStore.create();
const globalMutations = PromisesStore.create();

/** Selects if any remote store is currently querying */
export const isQuerying = globalQueries.store.leaves.busy();

/** Selects if any remote store is currently mutating */
export const isMutating = globalMutations.store.leaves.busy();

/** Selects if any remote store is current querying or fetching */
export const isPending = yrsa.computed([isQuerying, isMutating], ([q, m]) => q || m);

/** Selects if the host has indicated that it's currently running a blocking RPC, or if any remote store is currently querying or mutating */
export const isBusy = yrsa.computed([isPending, HostStore.isBusy], ([p, b]) => p || b);

export type Call = <T>(method: string, params?: RequestParams) => PromiseLike<T>;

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

    const query = makeTrackedCall(name, [queries.track, globalQueries.track]);
    const mutate = makeTrackedCall(name, [mutations.track, globalMutations.track]);

    const store = yrsa.create<T>(({ set }) => {
        subscribe<T>(name, set, () => query("get"), options.debug);
        return initial;
    });

    const isQuerying = queries.store.leaves.busy();
    const isMutating = mutations.store.leaves.busy();
    const isPending = yrsa.computed([isQuerying, isMutating], ([q, m]) => q || m);
    const isBusy = yrsa.computed([isPending, HostStore.isBusy], ([p, b]) => p || b);

    return {
        store,
        query,
        mutate,
        isQuerying,
        isMutating,
        isPending,
        isBusy,
    };
};

const makeTrackedCall = (prefix: string, trackers: PromisesStore.Tracker[]): Call => {
    return async <T>(method: string, params?: RequestParams) => {
        const promise = connectionCall<T>(`${prefix}.${method}`, params);
        for (const tracker of trackers) {
            void tracker(promise);
        }
        return await promise;
    };
};
