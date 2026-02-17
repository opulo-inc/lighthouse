/*
 * Copyright (c) 2026 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Unsubscribe } from "@glimmer/common/yrsa";

import { subscribe as _subscribe } from "./client";

/**
 * A slightly more opinionated subscribe function that matches the typical usage pattern for RPC controller stores,
 * and adds optional debug logging.
 */
export function subscribe<T>(name: string, callback: (value: T) => void, debug: boolean = false): Unsubscribe {
    const disposer = _subscribe<T>(name, (value) => {
        if (debug) {
            console.debug(`update ${name}:`, value);
        }
        callback(value);
    });

    return disposer.dispose;
}
