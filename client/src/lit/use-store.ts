/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { IDisposable } from "@glimmer/common/disposable";
import { asSet, type SetLike } from "@glimmer/common/set";
import { checkChangedKeys, Store } from "@glimmer/common/store";
import type { RecordChangeEventData } from "@glimmer/common/value-notifier";
import { ReactiveElement, type ReactiveController } from "./aliases";

export type UseStoreOptions = {
    watchedKeys?: SetLike<PropertyKey>;
};

/**
 * A decorator that creates a new Lit reactive property that's bound to a Store instance.
 *
 * Whenever the Store's state updates, it'll trigger an element update via `LitElement.requestUpdate()`.
 *
 * A subset of the Store's properties can be listened to by using the `watchedKeys` option.
 *
 */
export function useStore(options?: UseStoreOptions) {
    options = { ...options };

    return <T extends ReactiveElement>(proto: T, propertyName: PropertyKey): any => {
        const controllerMap = new WeakMap<ReactiveElement, StoreConsumer<unknown>>();

        (proto.constructor as typeof ReactiveElement).addInitializer((element: ReactiveElement) => {
            controllerMap.set(element, new StoreConsumer(element, propertyName, options.watchedKeys));
        });

        /* Proxy any existing setter for this property and use it to notify the controller of an updated value */
        const sourceDescriptor = Object.getOwnPropertyDescriptor(proto, propertyName);

        const descriptor = createPropertySetterSpyDescriptor(
            sourceDescriptor,
            (owner: ReactiveElement, value: Store<unknown>) => {
                controllerMap.get(owner)?.hostStorePropertyChanged(value);
            },
        );
        Object.defineProperty(proto, propertyName, descriptor);
        return;
    };
}

/**
 * Reactive controller that implements `@useStore()`'s functionality.
 *
 * Typically not used directly, but can be for advanced use cases.
 */
export class StoreConsumer<T = unknown> implements ReactiveController {
    private _subscription: IDisposable | null = null;
    private _watchedKeys: Set<PropertyKey> | null = null;

    constructor(
        public readonly host: ReactiveElement,
        public readonly property: PropertyKey,
        watchedKeys?: SetLike<PropertyKey>,
    ) {
        this.watchedKeys = watchedKeys;
        host.addController(this);
    }

    public set watchedKeys(value: SetLike<PropertyKey> | null | undefined) {
        this._watchedKeys = value ? asSet(value) : null;
    }

    public get watchedKeys(): Set<PropertyKey> | null {
        return this._watchedKeys ?? null;
    }

    public get store(): Store<T> | null {
        const store = (this.host as unknown as Record<PropertyKey, Store<T>>)[this.property];
        return store ?? null;
    }

    public get state(): T | null {
        return this.store?.state ?? null;
    }

    private _lastStore?: Store<T> | null = null;

    public hostStorePropertyChanged(value: Store<T> | undefined) {
        if (Object.is(this._lastStore, value)) {
            return;
        }

        this._lastStore = value ?? null;

        this._attach();

        if (this.host.hasUpdated) {
            this.host.requestUpdate();
        }
    }

    hostConnected() {
        this._attach();
    }

    hostDisconnected() {
        this._detach();
    }

    private _handleStoreStateChange = ({ changedKeys }: RecordChangeEventData<T>) => {
        if (checkChangedKeys(changedKeys, this._watchedKeys)) {
            this.host.requestUpdate(this.property);
        }
    };

    private _attach() {
        /* Cleanup any existing subscription */
        this._subscription?.dispose();
        this._subscription = this.store?.onStateChange(this._handleStoreStateChange) ?? null;

        // When re-attached, re-render the host, as the store may have changed while detached.
        if (this.host.hasUpdated) {
            this.host.requestUpdate(this.property);
        }
    }

    private _detach() {
        this._subscription?.dispose();
    }
}

/** Helper for creating an Object property that invokes a callback every time the property is set. */
function createPropertySetterSpyDescriptor<C extends object = object, V = unknown>(
    source: PropertyDescriptor | null | undefined,
    callback: (owner: C, value: V) => void,
) {
    let newDescriptor: PropertyDescriptor;

    if (!source) {
        const valueMap = new WeakMap<C, unknown>();
        newDescriptor = {
            get: function (this: C): V {
                return valueMap.get(this) as V;
            },
            set: function (this: C, value: V) {
                valueMap.set(this, value);
                callback(this, value);
            },
            configurable: true,
            enumerable: true,
        };
    } else {
        const { set: sourceSet } = source;
        newDescriptor = {
            ...source,
            set: function (this: C, value: V) {
                sourceSet?.call(this, value);
                callback(this, value);
            },
        };
    }

    return newDescriptor;
}
