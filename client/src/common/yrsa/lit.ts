/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { ReactiveController, ReactiveControllerHost, ReactiveElement } from "lit";
import type { ISelector, IStore, Unsubscribe } from "./store";

type Host = ReactiveControllerHost & ReactiveElement;

export class SelectorController<K> implements ReactiveController {
    constructor(
        public readonly host: Host,
        public readonly selector: ISelector<K>,
    ) {
        host.addController(this);
    }

    public get(): K {
        return this.selector.get();
    }

    private _unsubscribe: Unsubscribe | null = null;

    hostConnected(): void {
        this._unsubscribe?.();
        this._unsubscribe = this.selector.subscribe(this._handleSelect);

        // When re-attached, re-render the host, as the store may have changed while detached.
        if (this.host.hasUpdated) {
            this.host.requestUpdate();
        }
    }

    private _handleSelect = () => {
        this.host.requestUpdate();
    };

    hostDisconnected(): void {
        this._unsubscribe?.();
        this._unsubscribe = null;
    }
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
