/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { IDisposable } from "./disposable";
import { Emitter, type Event } from "./events";

/**
 * A basic wrapper over a value that fires an event when the value is changed.
 *
 * More sophisticated observable implementations exist, but this one is simple
 * and effective enough for our purposes.
 *
 * Adapted from @lit/context's ValueNotifier:
 * - https://github.com/lit/lit/blob/aa4fc3eff349b202861e597ef7554934b9eaa19a/packages/context/src/lib/value-notifier.ts
 */
export class ValueNotifier<T> implements IDisposable {
    private _value!: T;
    private _onChange = new Emitter<T>();
    onChange = this._onChange.event;

    get(): T {
        return this._value;
    }

    set(value: T, force: boolean = false): void {
        const update = force || !Object.is(value, this._value);
        this._value = value;
        if (update) {
            this.notify();
        }
    }

    notify() {
        this._onChange.fire(this._value);
    }

    dispose() {
        this._onChange.dispose();
    }
}

export type RecordChangeEventData<T> = { value: T; changedKeys: Set<PropertyKey> | undefined };
export type RecordChangeEvent<T> = Event<RecordChangeEventData<T>>;

/**
 * A basic wrapper over a Record that fires an event when any of the keys change.
 *
 * It's similar to `ValueNotifier`, however, it uses Object.assign instead of wholesale re-assigning the value.
 * The event type is `RecordChangeEvent<T>`, which provides the value as well as a set of changed keys.
 *
 * The notification behavior only applies to the top-level keys. Nested collections (arrays, maps, records, etc.) will
 * not automatically trigger a change notification. Use `notify()` to manually fire the onChange event.
 *
 */
export class RecordNotifier<T> implements IDisposable {
    private _value!: T;
    private _onChange = new Emitter<RecordChangeEventData<T>>();

    constructor(initialValue?: T) {
        this._value = initialValue as T;
    }

    onChange = this._onChange.event;

    get(): T {
        return this._value;
    }

    set(value: Partial<T>): void {
        if (this._value === undefined) {
            this._value = value as T;
        }

        Object.assign(this._value as object, value);
        const changedKeys = new Set(Object.keys(value));

        this.notify(changedKeys);
    }

    notify(changedKeys?: Set<PropertyKey>) {
        this._onChange.fire({ value: this._value, changedKeys });
    }

    dispose() {
        this._onChange.dispose();
    }
}
