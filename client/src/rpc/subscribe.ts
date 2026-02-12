/*
 * Copyright (c) 2026 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Unsubscribe } from "@glimmer/common/yrsa";

import { subscribe as _subscribe } from "./client";

/**
 * A slightly more opinionated subscribe function that matches the typical usage pattern for RPC controller stores.
 *
 * This function takes care of unpacking the single-value notification payloads into direct values, and optionally
 * handles fetching the initial value via a provided `getInitial` function.
 */
export function subscribe<T>(
    name: string,
    callback: (value: T) => void,
    getInitial: (() => PromiseLike<T>) | null,
    debug: boolean = false,
): Unsubscribe {
    if (getInitial) {
        getInitial().then((initial) => {
            if (debug) {
                console.debug(`initial ${name}:`, initial);
            }
            callback(initial);
        });
    }

    const disposer = _subscribe<[T]>(name, ([value]) => {
        if (debug) {
            console.debug(`update ${name}:`, value);
        }

        callback(value);
    });

    return disposer.dispose;
}
