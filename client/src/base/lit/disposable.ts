/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement } from "lit";
import type { Constructor } from "../types";
import { Disposables, type IDisposable } from "../disposable";

/**
 * LitElement mixin that tracks Disposables, automatically disposing of all
 * of them when the element is removed.
 */
export const WithDisposable = <T extends Constructor<LitElement>>(
    superClass: T,
) => {
    class DisposableElement extends superClass {
        private _disposables = new Disposables();

        override disconnectedCallback(): void {
            super.disconnectedCallback();
            this._disposables.dispose();
        }

        public addDisposable<D extends IDisposable>(item: D): D {
            return this._disposables.add(item)[0];
        }

        public addDisposables(...items: IDisposable[]) {
            return this._disposables.add(...items);
        }

        public removeDisposable(item: IDisposable) {
            this._disposables.disposeAndRemove(item);
        }
    }
    return DisposableElement as Constructor<DisposableElement> & T;
};
