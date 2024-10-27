/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { isArray, isIterable } from "./types";

export function asArray<T>(x: Iterable<T>): T[];
export function asArray<T>(x: T | T[]): T[];
export function asArray<T>(x: T | readonly T[]): readonly T[];
export function asArray<T>(x: T | T[] | Iterable<T>): T[] {
    if (isArray(x)) {
        return x;
    }
    if (isIterable(x)) {
        return Array.from(x);
    }
    return [x];
}

const collator = new Intl.Collator(undefined, { numeric: true });

export function sortedUsingNumeric<T>(array: T[], getter: (item: T) => string = (item) => item as string) {
    return array.slice().sort((a, b) => collator.compare(getter(a), getter(b)));
}

export function unique<T>(array: T[] | undefined | null) {
    const set = new Set(array ?? []);
    return Array.from(set);
}

/**
 * A bounded double-ended queue.
 * Items can be added or removed from the beginning or end. If the queue is
 * full, adding an item to one end will remove it from the other.
 */
export class BoundedDeque<T> {
    private _store: Array<T> = new Array<T>();

    constructor(public readonly maxSize: number) {}

    get length(): number {
        return this._store.length;
    }

    clear() {
        this._store.length = 0;
    }

    asArray() {
        return this._store.slice();
    }

    popFirst(): T | undefined {
        return this._store.shift();
    }

    popLast(): T | undefined {
        return this._store.pop();
    }

    pushEnd(...items: T[]): number {
        for (const item of items) {
            if (this._store.length == this.maxSize) {
                this.popFirst();
            }
            this._store.push(item);
        }
        return this.length;
    }

    pushStart(...items: T[]): number {
        for (const item of items) {
            if (this._store.length == this.maxSize) {
                this.popLast();
            }
            this._store.unshift(item);
        }
        return this.length;
    }

    at(index: number): T | undefined {
        return this._store.at(index);
    }

    map<U>(callbackfn: (value: T, index: number, array: T[]) => U, thisArg?: any): U[] {
        return this._store.map<U>(callbackfn, thisArg);
    }

    [Symbol.iterator]() {
        return this._store[Symbol.iterator]();
    }
}
