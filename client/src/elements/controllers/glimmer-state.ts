/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { type ReactiveController, type ReactiveControllerHost } from "lit";
import type { IDisposable } from "../../base/disposable";
import { intersection } from "../../base/set";
import type { GlimmerState } from "../../core/glimmer";
import { glimmer } from "../../core/globals";

/**
 * A reactive controller that watches the global Glimmer instance for changes
 * to its state and requests updates to its host element.
 *
 * A subset of GlimmerState's keys can be watched, reducing the number of render
 * cycles.
 */
export class GlimmerStateController implements ReactiveController {
    public watchedKeys: Set<string>;
    private _subscription?: IDisposable;

    constructor(
        private _host: ReactiveControllerHost,
        ...watchedKeys: (keyof GlimmerState)[]
    ) {
        this.watchedKeys = new Set(watchedKeys);
        _host.addController(this);
    }

    get value(): GlimmerState {
        return glimmer.state;
    }

    hostConnected() {
        this._subscription = glimmer.onStateChange(([_, changedKeys]) => {
            // No watched keys means every change causes an update.
            if (this.watchedKeys.size == 0) {
                this._host.requestUpdate();
            }

            const watchedChangedKeys = intersection(
                this.watchedKeys,
                changedKeys,
            );

            if (watchedChangedKeys.size == 0) {
                return;
            }

            this._host.requestUpdate();
        });
    }

    hostDisconnected() {
        this._subscription?.dispose();
    }
}
