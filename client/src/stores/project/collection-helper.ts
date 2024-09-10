/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/* Helpers for dealing with collections */

export type Collection<T = unknown> = { collection: Record<string, T>; predicate: (T: unknown) => boolean };
export type NamedCollections<T = unknown> = Record<string, Collection<T>>;

export function findCollectionForKey(collections: NamedCollections, key: string) {
    for (const [name, { collection }] of Object.entries(collections)) {
        if (collection[key]) {
            return { name, collection };
        }
    }
    return { name: "", collection: null };
}
export function findCollectionForItem<T>(collections: NamedCollections<T>, item: T) {
    for (const [name, { collection, predicate }] of Object.entries(collections)) {
        if (predicate?.(item)) {
            return { name, collection };
        }
    }
    return { name: "", collection: null };
}
export function findItemByKey<T>(collections: NamedCollections<T>, key: string): T | null {
    const { collection } = findCollectionForKey(collections, key);
    return collection ? ((collection[key] as T) ?? null) : null;
}
