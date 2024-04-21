/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { ReactiveElement, type ReactiveController, type ReactiveControllerHost } from "lit";
import { state } from "lit/decorators.js";
import type { IDisposable } from "../../base/disposable";
import { getByPath } from "../../base/object";
import type { GlimmerState } from "../../core/glimmer";
import { glimmer } from "../../core/globals";

/**
 * Property decorator for LitElement that creates a reactive property that is
 * attached to Glimmer's global state.
 *
 * The passed in path can be used to access nested properties on the GlimmerState
 * object.
 */
export function glimmerState(path: string) {
    return <T extends ReactiveElement>(proto: T, name: string): any => {
        (proto.constructor as typeof ReactiveElement).addInitializer((element: ReactiveElement): void => {
            new GlimmerStateConsumer(element, path, name);
        });
        return state()(proto, name);
    };
}

/**
 * A reactive controller that watches the global Glimmer instance for changes
 * to its state and requests updates to its host element. This is typically
 * constructed using the `@glimmerState` decorator.
 */
export class GlimmerStateConsumer implements ReactiveController {
    private _subscription?: IDisposable;

    constructor(
        private _host: ReactiveControllerHost,
        private _path: string,
        private _propertyName: PropertyKey,
    ) {
        _host.addController(this);
    }

    private _update(state: GlimmerState) {
        const val = getByPath(state, this._path);
        console.warn("updated", this._path, val);
        // eslint-disable-next-line @typescript-eslint/no-unsafe-member-access
        (this._host as any)[this._propertyName] = val;
    }

    hostConnected() {
        if (this._subscription) {
            return;
        }

        const rootKey = this._path.split(".")[0] as string;

        // Listen for changes
        this._subscription = glimmer.onStateChange(([state, changedKeys]) => {
            if (!changedKeys.has(rootKey)) {
                return;
            }
            this._update(state);
        });

        // Assign initial value
        this._update(glimmer.state);
    }

    hostDisconnected() {
        this._subscription?.dispose();
    }
}
