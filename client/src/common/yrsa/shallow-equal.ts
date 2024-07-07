/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * Checks if two values are "shallow" equal.
 *
 * Shallow equality means that as long as the objects *hold* the same data, they are equal. Two different objects with
 * the same keys and values are shallowly equal even when they are not strictly equal. See `shallow-equal.test.ts` for
 * examples.
 */
export function shallowEqual<T>(a: T, b: T) {
    if (Object.is(a, b)) {
        return true;
    }

    if (a === null || b === null || typeof a !== "object" || typeof b !== "object") {
        return false;
    }

    if (isMap(a) && isMap(b)) {
        if (a.size !== b.size) {
            return false;
        }
        for (const [k, v] of a) {
            if (!Object.is(v, b.get(k))) {
                return false;
            }
        }
        return true;
    }

    if (isSet(a) && isSet(b)) {
        if (a.size !== b.size) {
            return false;
        }
        for (const v of a) {
            if (!b.has(v)) {
                return false;
            }
        }
        return true;
    }

    const aKeys = Object.keys(a);
    const bKeys = Object.keys(b);

    if (aKeys.length != bKeys.length) {
        return false;
    }

    const hasOwnProp = Object.prototype.hasOwnProperty;

    for (const k of aKeys) {
        if (!hasOwnProp.call(b, k) || !Object.is(a[k as keyof T], b[k as keyof T])) {
            return false;
        }
    }
    return true;
}

function isSet<T = unknown>(value: unknown): value is Set<T> {
    return value instanceof Set;
}

function isMap<K = unknown, V = unknown>(value: unknown): value is Map<K, V> {
    return value instanceof Map;
}
