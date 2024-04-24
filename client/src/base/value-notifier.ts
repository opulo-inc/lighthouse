/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Emitter } from "./events";

/**
 * A basic wrapper over a value that fires an event when the value is changed.
 *
 * More sophisticated observable implementations exist, but this one is simple
 * and effective enough for our purposes.
 *
 * Adapted from @lit/context's ValueNotifier:
 * - https://github.com/lit/lit/blob/aa4fc3eff349b202861e597ef7554934b9eaa19a/packages/context/src/lib/value-notifier.ts
 */
export class ValueNotifier<T> {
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
            this._onChange.fire(this._value);
        }
    }
}
