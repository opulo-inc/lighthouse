/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { ReactiveController, ReactiveControllerHost } from "@glimmer/lit";

/**
 * A simple helper for keeping track of outstanding promises and updating the host element when busy or idle.
 *
 * This is useful for keeping track of RPCs spawned by element events, and is more lightweight than lit's `task` helper.
 *
 */
export class BusyKeeper implements ReactiveController {
    public readonly promises: Set<Promise<unknown>> = new Set();
    public isConnected: boolean = false;
    public counter: number = 0;

    constructor(
        public readonly host: ReactiveControllerHost,
        public options: { onBusy: boolean; onIdle: boolean },
    ) {
        host.addController(this);
    }

    hostConnected() {
        this.isConnected = true;
        this.promises.clear();
    }

    hostDisconnected(): void {
        this.isConnected = false;
        this.promises.clear();
    }

    track<T = unknown>(p: Promise<T>): Promise<T> {
        const wasIdle = this.isIdle;

        this.counter++;

        this.promises.add(p);
        void p.finally(() => this.untrack(p));

        if (wasIdle && this.options.onBusy && this.isConnected) {
            this.host.requestUpdate();
        }

        return p;
    }

    untrack(p: Promise<unknown>): void {
        if (!this.promises.delete(p)) {
            return;
        }

        if (this.options.onIdle && this.isIdle && this.isConnected) {
            this.host.requestUpdate();
        }
    }

    get isIdle(): boolean {
        return !this.isBusy;
    }

    get isBusy(): boolean {
        return this.promises.size !== 0;
    }
}
