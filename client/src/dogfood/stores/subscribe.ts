/*
 * Copyright (c) 2026 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { NotificationCallback } from "@glimmer/common/jsonrpc";
import type { Unsubscribe } from "@glimmer/common/yrsa";
import { subscribe as _subscribe, subscribeWithInitial } from "@glimmer/stores/rpc-client";

export function subscribe<T>(
    name: string,
    onEvent: (value: T) => void,
    getInitial: (() => PromiseLike<T>) | null,
    debug: boolean = false,
): Unsubscribe {
    const update: NotificationCallback<[T]> = ([value]) => {
        if (debug) {
            console.debug(`update ${name}:`, value);
        }
        onEvent(value);
    };

    if (getInitial) {
        return subscribeWithInitial<[T]>(name, update, async () => {
            const initial = await getInitial();
            if (debug) {
                console.debug(`initial ${name}:`, initial);
            }
            return [initial];
        }).dispose;
    }

    return _subscribe<[T]>(name, update).dispose;
}
