/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * Exposes host-provided metainformation.
 */

import { create } from "@glimmer/common/yrsa";

import { call } from "./client";
import { subscribe } from "./subscribe";

export type Host = {
    started_ms: number;
    clients: number;
    busy: boolean;
    current_blocking_call: BlockingCall | null;
    last_blocking_call: BlockingCall | null;
};

export type BlockingCall = {
    name: string;
    ulid: string;
    start_ms: number;
    finish_ms: number | null;
    duration_ms: number;
};

const store = create<Host>(({ set }) => {
    subscribe<Host>("host", set, () => call("host.get"), false);
    return {
        started_ms: 0,
        clients: 0,
        busy: false,
        current_blocking_call: null,
        last_blocking_call: null,
    };
});

export { store };
export const isBusy = store.leaves.busy();
