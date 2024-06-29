/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * Stores are a rudimentary implementation of the *Store* pattern found in many state
 * management libraries.
 *
 * This implementation stops far short of typical full-blown, granular, signal-backed
 * libraries. It just encapsulates a *state* along with a change event. The present
 * implementation is at its maximum allowable level of complexity - any more, and
 * we should switch to a more fleshed out, robust third-party library.
 *
 * References:
 * - https://mobx.js.org/defining-data-stores.html#stores
 * - https://pinia.vuejs.org/core-concepts/
 */

import { RecordNotifier, type RecordChangeEvent } from "@glimmer/common/value-notifier";
import { type IDisposable } from "./disposable";
import { asSet, hasAny, type SetLike } from "./set";

export interface IStore<T> extends IDisposable {
    state: T;
    onStateChange: RecordChangeEvent<T>;
    notifyStateChange(changedKeys?: Set<PropertyKey>): void;
}

/**
 * Generic base class for a Store with the given state type.
 *
 * A store has a `state` and an associated event `onStateChange()`. Modifications to the state
 * will cause `onStateChange` to fire, creating basic reactivity. This only applies to top-level
 * keys of the state object, any nested, mutable items will not trigger `onStateChange` automatically.
 * Just like with the underlying `RecordNotifier` implementation, assigning to state **merges** the
 * changes, it does not replace the state. For example:
 *
 * @example
 * ```ts
 * const store = new Store({a: 1, b: 2});
 * store.state = {b: 3};
 * // store.state is now {a: 1, b: 3}.
 * ```
 *
 */
export class Store<T> implements IStore<T> {
    constructor(initialState: T) {
        this._state.set(initialState ?? {});
    }

    dispose() {
        this._state.dispose();
        for (const disposer of this._attachedStores.values()) {
            disposer.dispose();
        }
        this._attachedStores.clear();
    }

    private _state = new RecordNotifier<T>();

    public get state(): T {
        return this._state.get();
    }
    public set state(value: Partial<T>) {
        this._state.set(value);
    }
    public onStateChange = this._state.onChange;
    public notifyStateChange(changedKeys?: Set<PropertyKey>) {
        return this._state.notify(changedKeys);
    }

    private _attachedStores = new Map<Store<any>, IDisposable>();

    /**
     * Attach another store to this store.
     *
     * This causes changes on the other store to trigger state changes on this store. This is useful in cases of
     * nested stores, but should be used with care.
     *
     * `watchKeys` can be used to only trigger `onStateChange` when certain keys in the other store change. Likewise,
     * `notifyKeys` sets the `changedKeys` argument when `onStateChange` is fired. Finally, to completely customize
     * the behavior, you can pass a `callback`.
     */
    public attachStore<T>(other: Store<T>, { watchKeys, notifyKeys, callback }: AttachStoreOptions = {}) {
        const notifyKeysAsSet = notifyKeys ? asSet(notifyKeys) : new Set([attachedStore]);

        const disposeListener = other.onStateChange(({ changedKeys }) => {
            if (callback) {
                callback(changedKeys);
                return;
            }

            if (checkChangedKeys(changedKeys, watchKeys)) {
                this.notifyStateChange(notifyKeysAsSet);
            }
        });

        this._attachedStores.set(other, disposeListener);
    }

    public detachStore(other: Store<any>) {
        this._attachedStores.get(other)?.dispose();
        this._attachedStores.delete(other);
    }
}

type AttachStoreOptions = {
    watchKeys?: SetLike<PropertyKey>;
    notifyKeys?: SetLike<PropertyKey>;
    callback?: (changedKeys?: Set<PropertyKey>) => any;
};

/**
 * A special symbol used to indicate that a store attached with `attachStore` triggered `onStateChange`.
 */
export const attachedStore = Symbol("attachedStore");

/**
 * A helper that checks if any of the keys in `watchedKeys` are in `changedKeys`. Useful for callbacks invoked
 * by `onStateChange`.
 *
 * There are two special cases:
 * - if `watchedKeys` is null, this always returns true. This is so that omitting `watchedKeys` means that we aren't
 *   filtering on keys at all.
 * - if `changedKeys` is null but `watchedKeys` isn't, then this returns false. This can happen when using
 *   `notifyStateChange()` without an argument.
 */
export function checkChangedKeys(
    changedKeys: Set<PropertyKey> | null | undefined,
    watchedKeys: SetLike<PropertyKey> | null | undefined,
) {
    if (watchedKeys == null) {
        return true;
    }
    if (changedKeys == null) {
        return false;
    }
    return hasAny(changedKeys, ...watchedKeys);
}
