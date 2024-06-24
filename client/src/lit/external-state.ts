/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { IDisposable } from "@glimmer/common/disposable";
import type { Event } from "@glimmer/common/events";
import { getByPath } from "@glimmer/common/object";
import { ReactiveElement, state as litState, type ReactiveController } from "./aliases";

export type StateChangeEventData<T> = {
    state: T;
    changedKeys: Set<keyof T>;
};
export type StateChangeEvent<T> = Event<StateChangeEventData<T>>;

export type ExternalStateAdapter<T> = {
    /**
     * Fetch the initial state. Can be omitted, in which case the state property
     * won't be set until the change event fires *after* the element subscibes.
     * */
    get?(): T | undefined;
    /**
     * An event that's emitted when the state changes.
     */
    subscribe: StateChangeEvent<T>;
};

/**
 * Creates reactive state from some external source.
 *
 * This is a low-level primitive used to build higher-level helpers for binding
 * state from specific kinds of resources.
 *
 * The passed in path can be used to access nested properties on the state
 * object.
 */
export function externalState<StateT>(state: ExternalStateAdapter<StateT>, path?: string) {
    // Note: it would be nice to have propertyName constrained to only include optional properties,
    // but [keyof T] doesn't work on protected or private members.
    return <T extends ReactiveElement>(proto: T, propertyName: PropertyKey): any => {
        (proto.constructor as typeof ReactiveElement).addInitializer((element: ReactiveElement): void => {
            new ExternalStateConsumer<StateT>(element, propertyName, state, path);
        });
        return litState({ hasChanged: () => true })(proto, propertyName);
    };
}

/**
 * A reactive controller that implements `@externalState`'s behavior. It subscribes
 * to state changes and triggers element updates.
 */
export class ExternalStateConsumer<StateT> implements ReactiveController {
    private _subscription?: IDisposable;

    constructor(
        public readonly host: ReactiveElement,
        private _hostPropertyName: PropertyKey,
        private _state: ExternalStateAdapter<StateT>,
        private _statePath?: string,
    ) {
        host.addController(this);
    }

    private _update(state: StateT | undefined) {
        const val =
            this._statePath === undefined ? state : getByPath(state as Record<PropertyKey, unknown>, this._statePath);
        // eslint-disable-next-line @typescript-eslint/no-unsafe-member-access
        (this.host as any)[this._hostPropertyName] = val;
    }

    hostConnected() {
        if (this._subscription) {
            return;
        }

        const rootKey = this._statePath?.split(".")[0] as keyof StateT | undefined;

        // Listen for changes
        this._subscription = this._state.subscribe(({ state, changedKeys: changed }) => {
            if (rootKey === undefined || changed.has(rootKey)) {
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
