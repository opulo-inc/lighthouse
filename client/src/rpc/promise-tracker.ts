/*
 * Copyright (c) 2026 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import * as yrsa from "@glimmer/common/yrsa";

export type Store = yrsa.IStore<{
    busy: boolean;
    idle: boolean;
    outstanding: number;
}>;

export type Track = <T>(p: Promise<T>) => Promise<T>;

export type Tracker = {
    store: Store;
    track: Track;
};

/**
 * Creates a new store for keeping track of a set of outstanding promises.
 *
 * Useful to keep track of RPC calls or other async operations spawned by an element.
 */
export const create = (): Tracker => {
    const promises: Set<Promise<unknown>> = new Set();

    const store = yrsa.create(() => {
        return { busy: false, idle: false, outstanding: 0 };
    });

    const update = () => {
        store.set({
            busy: promises.size > 0,
            idle: promises.size === 0,
            outstanding: promises.size,
        });
    };

    const track = async <T>(p: Promise<T>) => {
        promises.add(p);
        update();

        try {
            return await p;
        } finally {
            promises.delete(p);
            update();
        }
    };

    return { store, track };
};
