/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Disposables, type IDisposable, type IDisposables } from "@glimmer/common/disposable";
import type { ReactiveController, ReactiveControllerHost } from "./aliases";

/**
 * Reactive controller that manages disposing any Disposables whenever the
 * element is disconnected.
 */
export class DisposableController implements ReactiveController, IDisposables {
    private _disposables = new Disposables();

    constructor(host: ReactiveControllerHost) {
        host.addController(this);
    }

    hostConnected(): void {
        if (this._disposables.isDisposed) {
            this._disposables = new Disposables();
        }
    }
    hostDisconnected(): void {
        this.dispose();
    }

    add<T extends IDisposable[]>(...items: T): T {
        return this._disposables.add(...items);
    }

    dispose(): void {
        this._disposables.dispose();
    }

    get isDisposed() {
        return this._disposables.isDisposed;
    }

    disposeAndRemove<T extends IDisposable>(item: T): void {
        this._disposables.disposeAndRemove(item);
    }
}
