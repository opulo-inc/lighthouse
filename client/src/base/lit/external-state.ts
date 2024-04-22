/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { ReactiveElement, type ReactiveController, type ReactiveControllerHost } from "lit";
import { state as litState } from "lit/decorators.js";
import type { IDisposable } from "../../base/disposable";
import { getByPath } from "../../base/object";
import type { Event } from "../events";

export type StateChangeEventData<T> = {
    state: T;
    changed: Set<keyof T>;
};

export type ExternalStateAdapter<T> = {
    /** Fetch the initial state. Can be omitted, in which case the state property
     * won't be set under the change event fires *after* the element subscibes. */
    get?(): T | undefined;
    /**
     * An event that's emitted when the state changes.
     */
    subscribe: Event<StateChangeEventData<T>>;
};

/**
 * Creates reactive state from some external source.
 *
 * This is a low-level primitive used to build higher-level helpers for binding
 * state from specific kinds of resources.
 *
 * The passed in path can be used to access nested properties on the state
 * object.
 *
 * The destination property must be optional.
 */
export function externalState<StateT>(path: string, state: ExternalStateAdapter<StateT>) {
    // Note: it would be nice to have propertyName constrained to only include optional properties,
    // but [keyof T] doesn't work on protected or private members.
    return <T extends ReactiveElement>(proto: T, propertyName: PropertyKey): any => {
        (proto.constructor as typeof ReactiveElement).addInitializer((element: ReactiveElement): void => {
            new ExternalStateConsumer<StateT>(element, propertyName, path, state);
        });
        return litState()(proto, propertyName);
    };
}

/**
 * A reactive controller that implements `@externalState`'s behavior. It subscribes
 * to state changes and triggers element updates.
 */
export class ExternalStateConsumer<StateT> implements ReactiveController {
    private _subscription?: IDisposable;

    constructor(
        public readonly host: ReactiveControllerHost,
        private _hostPropertyName: PropertyKey,
        private _statePath: string,
        private _state: ExternalStateAdapter<StateT>,
    ) {
        host.addController(this);
    }

    private _update(state: StateT | undefined) {
        const val = getByPath(state as Record<PropertyKey, unknown>, this._statePath);
        // eslint-disable-next-line @typescript-eslint/no-unsafe-member-access
        (this.host as any)[this._hostPropertyName] = val;
    }

    hostConnected() {
        if (this._subscription) {
            return;
        }

        const rootKey = this._statePath.split(".")[0] as keyof StateT;

        // Listen for changes
        this._subscription = this._state.subscribe(({ state, changed }) => {
            if (changed.has(rootKey)) {
                this._update(state);
            }
        });

        // Assign initial value
        if (this._state.get) {
            this._update(this._state.get());
        }
    }

    hostDisconnected() {
        this._subscription?.dispose();
    }
}
