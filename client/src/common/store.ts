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
 * libraries. It just encapsulates a *state* along with a change event.
 *
 * References:
 * - https://mobx.js.org/defining-data-stores.html#stores
 * - https://pinia.vuejs.org/core-concepts/
 */

import { RecordNotifier, type RecordChangeEvent } from "@glimmer/common/value-notifier";
import type { IDisposable } from "./disposable";

export interface IStore<T> extends IDisposable {
    state: T;
    onStateChange: RecordChangeEvent<T>;
    notifyStateChange(changedKeys?: Set<PropertyKey>): void;
}

/**
 * Generic base class for a Store with the given state type.
 *
 * Takes care of creating a RecordNotifier state property along with an
 * onStateChange emitter and event.
 */
export class Store<T> implements IStore<T> {
    constructor(initialState?: Partial<T>) {
        if (initialState !== undefined) {
            this._state.set(initialState);
        }
    }

    dispose() {
        this._state.dispose();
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
}
