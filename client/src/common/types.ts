/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

export type Primitive = null | undefined | boolean | number | string | symbol | bigint;

export function isPrimitive(value: unknown): value is Primitive {
    return value === null || (typeof value != "object" && typeof value != "function");
}

export function isString(value: unknown): value is string {
    return typeof value === "string";
}

export function isNumber(value: unknown): value is number {
    return typeof value === "number" && !isNaN(value);
}

export function isIterable<T>(value: unknown): value is Iterable<T> {
    return isArray(value) || Symbol.iterator in Object(value);
}

export function isArray<T = unknown>(value: unknown): value is T[] {
    return Array.isArray(value);
}

export function isSet<T = unknown>(value: unknown): value is Set<T> {
    return value instanceof Set;
}

export function isMap<K = unknown, V = unknown>(value: unknown): value is Map<K, V> {
    return value instanceof Map;
}

// eslint-disable-next-line @typescript-eslint/no-unsafe-function-type
export function isFunction(obj: unknown): obj is Function {
    return typeof obj === "function";
}

// eslint-disable-next-line @typescript-eslint/no-wrapper-object-types
export function isObject(value: unknown): value is Object {
    return (
        typeof value === "object" &&
        value !== null &&
        !Array.isArray(value) &&
        !(value instanceof RegExp) &&
        !(value instanceof Date)
    );
}

export type Constructor<T = unknown> = new (...args: any[]) => T;
export type AnyFunction = (...args: any[]) => any;
export type InferArgs<T> = T extends (...t: [...infer Arg]) => any ? Arg : never;
export type InferReturn<T> = T extends (...t: [...infer Arg]) => infer Res ? Res : never;

/**
 * Plucks all property names from T that are optional.
 */
export type OptionalPropertyKeyOf<T extends object> = {
    [K in keyof T]-?: Record<PropertyKey, never> extends Pick<T, K> ? K : never;
}[keyof T];
