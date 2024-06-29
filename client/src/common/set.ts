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

/**
 * Set methods that are currently not well implemented in browsers.
 *
 * See https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Set
 */

export interface SetReadOperations<T> {
    [Symbol.iterator](): IterableIterator<T>;
    has(value: T): boolean;
    keys(): IterableIterator<T>;
    size: number;
}

/**
 * Returns true if all elements of the given set are in also in the superset.
 *
 * https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Set/isSupersetOf
 */
export function isSubsetOf<T>(set: SetReadOperations<T>, superset: SetReadOperations<T>): boolean {
    for (const elem of set) {
        if (!superset.has(elem)) {
            return false;
        }
    }
    return true;
}

/**
 * Returns true if all elements of the given subset are in also in set.
 *
 * https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Set/isSupersetOf
 */
export function isSupersetOf<T>(set: SetReadOperations<T>, subset: SetReadOperations<T>): boolean {
    for (const elem of subset) {
        if (!set.has(elem)) {
            return false;
        }
    }
    return true;
}

/**
 * Returns true if all the two sets have no elements in common.
 *
 * https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Set/isDisjointFrom
 */
export function isDisjointFrom<T>(setA: SetReadOperations<T>, setB: SetReadOperations<T>): boolean {
    if (setA.size <= setB.size) {
        for (const elem of setA) {
            if (setB.has(elem)) return false;
        }
    } else {
        for (const elem of setB.keys()) {
            if (setA.has(elem)) return false;
        }
    }
    return true;
}

/**
 * Returns a new set containing all elements in either set.
 *
 * https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Set/union
 */
export function union<T>(setA: SetReadOperations<T>, setB: SetReadOperations<T>): Set<T> {
    const _union = new Set<T>(setA);
    for (const elem of setB) {
        _union.add(elem);
    }
    return _union;
}

/**
 * Returns a new set containing elements that were present in both sets.
 *
 * https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Set/intersection
 */
export function intersection<T>(setA: SetReadOperations<T>, setB: SetReadOperations<T>): Set<T> {
    const _intersection = new Set<T>();
    for (const elem of setB) {
        if (setA.has(elem)) {
            _intersection.add(elem);
        }
    }
    return _intersection;
}

/**
 * Takes two sets and returns a new set containing elements which are in either
 * the first set or the second set, but not in both.
 *
 * https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Set/symmetricDifference
 */
export function symmetricDifference<T>(setA: SetReadOperations<T>, setB: SetReadOperations<T>): Set<T> {
    const _difference = new Set<T>(setA);
    for (const elem of setB) {
        if (_difference.has(elem)) {
            _difference.delete(elem);
        } else {
            _difference.add(elem);
        }
    }
    return _difference;
}

/**
 * Returns a new set containing elements in the first set but not in the second set.
 * https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Set/difference
 */
export function difference<T>(setA: SetReadOperations<T>, setB: SetReadOperations<T>): Set<T> {
    const _difference = new Set<T>(setA);
    for (const elem of setB) {
        _difference.delete(elem);
    }
    return _difference;
}
