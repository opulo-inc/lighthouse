/*
 * Copyright (c) 2026 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { RequestParams } from "@glimmer/common/jsonrpc";
import * as yrsa from "@glimmer/common/yrsa";
import { call } from "./client";
import * as MetaStore from "./meta";
import * as PromisesStore from "./promise-tracker";

/**
 * Global tracking for host-side RPC calls
 *
 * Note that calls made directly with the low-level `client.call` will not be automatically tracked, only the
 * higher-level `mutate` and `query` methods.
 * */

const queries = PromisesStore.create();
const mutations = PromisesStore.create();

/** Calls an RPC and tracks it as a query */
export async function query<T>(method: string, params?: RequestParams): Promise<T> {
    return await queries.track(call(method, params));
}

/** Calls an RPC and tracks it as a mutation */
export async function mutate<T>(method: string, params?: RequestParams): Promise<T> {
    return await mutations.track(call(method, params));
}

/** Selects if any remote store is currently querying */
export const isQuerying = queries.store.leaves.busy();

/** Selects if any remote store is currently mutating */
export const isMutating = mutations.store.leaves.busy();

/** Selects if any remote store is current querying or fetching */
export const isPending = yrsa.computed([isQuerying, isMutating], ([q, m]) => q || m);

/**
 * Selects if the host has indicated that it's currently running a blocking RPC, or if any remote store is
 * currently querying or mutating */
export const isBusy = yrsa.computed([isPending, MetaStore.isBusy], ([p, b]) => p || b);
