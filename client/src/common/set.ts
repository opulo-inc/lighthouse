/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { isIterable, isSet } from "./types";

export type SetLike<V = unknown> = Set<V> | Iterable<V>;

export function asSet<V = unknown>(value: SetLike<V>): Set<V> {
    if (isSet<V>(value)) {
        return value;
    }
    if (isIterable(value)) {
        return new Set(value);
    }
    throw new Error(`Value can not be converted to Set`);
}

export function hasAny<V = unknown>(set: SetLike<V>, ...values: V[]) {
    const setAsSet = asSet(set);

    /* Special case: if the set has no items, there are no values to be found. */
    if (setAsSet.size === 0) {
        return false;
    }

    for (const elem of values) {
        if (setAsSet.has(elem)) {
            return true;
        }
    }
    return false;
}
