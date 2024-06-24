/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { isIterable, isMap, isObject } from "./types";

/**
 * Map helpers
 */

export type MapLike<K = unknown, V = unknown> =
    | Map<K, V>
    | Iterable<readonly [K, V]>
    | Iterable<[K, V]>
    | Record<K extends PropertyKey ? K : never, V>;

export function asMap<K = unknown, V = unknown>(x: MapLike<K, V>): Map<K, V> {
    if (isMap<K, V>(x)) {
        return x;
    }
    if (isIterable(x)) {
        return new Map(x as Iterable<readonly [K, V]>);
    }
    if (isObject(x)) {
        return new Map(Object.entries(x)) as Map<K, V>;
    }
    throw new Error(`Value can not be converted to Map`);
}
