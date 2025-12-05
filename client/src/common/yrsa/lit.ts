/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { nothing, type ReactiveController, type ReactiveControllerHost, type ReactiveElement } from "lit";
import { isFunction } from "../types";
import type { ISelector, IStore, Unsubscribe } from "./store";

type Host = ReactiveControllerHost & ReactiveElement;

export class SelectorController<K> implements ReactiveController {
    private _unsubscribe: Unsubscribe | null = null;

    constructor(
        public readonly host: Host,
        public readonly selector: ISelector<K>,
    ) {
        host.addController(this);
    }

    public get(): K {
        return this.selector.get();
    }

    /**
     * Renders the given template if the selector's value is non-null, otherwise, render the fallback (or nothing)
     * This is a useful shortcut to skip rendering if the selected value isn't yet available.
     */
    public render(render: (value: NonNullable<K>) => unknown, fallback: () => unknown = () => nothing): unknown {
        return this.resolve(render, fallback);
    }

    /**
     * Like `render()`, but is generic so it doesn't exclusively work for rendering templates.
     */
    public resolve<R>(callback: (value: NonNullable<K>) => R, fallback: () => R): unknown {
        const value = this.get();
        if (value == null) {
            return fallback();
        }
        return callback(value);
    }

    // Reactive controller interface

    hostConnected(): void {
        this._attach();

        // When re-attached, re-render the host, as the store may have changed while detached.
        if (this.host.hasUpdated) {
            this.host.requestUpdate();
        }
    }

    hostDisconnected(): void {
        this._detach();
    }

    // Internals

    private _attach() {
        this._detach();
        this._unsubscribe = this.selector.subscribe(this._handleSelect);
    }

    private _detach() {
        this._unsubscribe?.();
        this._unsubscribe = null;
    }

    private _handleSelect = () => {
        this.host.requestUpdate();
    };
}

export function useSelector<K>(host: Host, selector: ISelector<K>): SelectorController<K> {
    return new SelectorController(host, selector);
}

export function useStore<S>(host: Host, store: IStore<S>): SelectorController<S> {
    return new SelectorController(
        host,
        store.select((s) => s),
    );
}

// NOTE: TODO: Since we're currently using experimental decorators, it's not possible to properly type check the property that this is used on.
// Once we switch to standard decorators, this can be fully type checked.
export function watch(selector: ISelector<unknown> | (() => ISelector<unknown>)) {
    return (proto: ReactiveElement, name: PropertyKey, descriptor: PropertyDescriptor): any => {
        const resolvedSelector = isFunction(selector) ? selector() : selector;

        const { get } = descriptor;

        let controller: SelectorController<any> | null = null;

        (proto.constructor as typeof ReactiveElement).addInitializer((element) => {
            controller = new SelectorController(element, resolvedSelector);
        });

        descriptor.get = function (): unknown {
            return controller?.get() ?? get?.call(this);
        };

        return descriptor;
    };
}
