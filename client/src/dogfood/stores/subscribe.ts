/*
 * Copyright (c) 2026 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Unsubscribe } from "@glimmer/common/yrsa";
import { subscribeOnConnect } from "@glimmer/stores/connection";

export function subscribe<T>(
    name: string,
    onEvent: (value: T) => void,
    getInitial: (() => PromiseLike<T>) | null,
    debug: boolean = false,
): Unsubscribe {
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
}
