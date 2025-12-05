/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { isObject } from "./types";

/**
 * Creates a new object from an existing object by retaining the keys and transforming the values.
 *
 * NOTE: Symbol keys will *not* be retained.
 *
 * See: https://remedajs.com/docs/#mapValues
 */
export function mapValues<T extends object, R>(
    obj: T,
    fn: (value: T[keyof T], key: keyof T) => R,
): { [K in keyof T]: R } {
    const result: { [key: string]: R } = {};
    for (const [key, value] of Object.entries(obj)) {
        result[key] = fn(<T[keyof T]>value, key as keyof T);
    }
    return result as { [K in keyof T]: R };
}

/**
 * Gets the value of a nested property specified by path.
 *
 * Note: it's possible to get some level of typesafety here (see types for
 * Lodash's Object.get), but the amount of nonsense needed just isn't worth it.
 */
export function getByPath<TResult = unknown>(obj: object, path: string): TResult | undefined;
export function getByPath<TResult = unknown>(obj: object, path: string, defaultValue: TResult): TResult;
export function getByPath<TResult = unknown>(obj: object, path: string, defaultValue?: TResult): TResult | undefined {
    const keys = path.split(".");

    let result: Record<string, unknown> | TResult | undefined = obj as Record<string, unknown>;

    for (const key of keys) {
        if (!isObject(result)) {
            break;
        }

        result = result[key] as Record<string, unknown>;
    }

    if (result === undefined) {
        result = defaultValue;
    }
    return result as TResult | undefined;
}

export function setByPath(obj: object, path: string, value: unknown, create: boolean = false) {
    const keys = path.split(".");

    let record: Record<string, unknown> = obj as Record<string, unknown>;

    for (const key of keys.slice(0, -1)) {
        if (!isObject(record)) {
            break;
        }
        if (record[key] === undefined && create) {
            record[key] = {};
        }
        record = record[key] as Record<string, unknown>;
    }

    if (!isObject(record)) {
        return;
    }

    const finalKey = keys.at(-1) as string;
    record[finalKey] = value;
}

export type UnflattenResult<V = unknown> = { [k: string]: V | UnflattenResult<V> };

export function unflatten<V = unknown>(obj: Record<PropertyKey, V>): UnflattenResult<V>;
export function unflatten(obj: object): UnflattenResult<unknown>;
export function unflatten(obj: object): UnflattenResult<unknown> {
    const result = {};
    for (const [k, v] of Object.entries(obj)) {
        setByPath(result, k, v, true);
    }
    return result;
}
