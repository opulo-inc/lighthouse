/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 *
 * Yrsa's main implementation covers creating Stores and Selectors.
 *
 * Refs:
 * - https://github.com/pmndrs/zustand/blob/main/src/vanilla.ts
 * - https://github.com/pmndrs/zustand/blob/main/src/middleware/subscribeWithSelector.ts
 * - https://github.com/pmndrs/zustand#using-subscribe-with-selector
 * - https://github.com/ivoilic/zustand-ards
 *
 */

import type { IDisposable } from "../disposable";
import { Emitter, Event } from "../events";
import { mapValues } from "../object";
import { isFunction } from "../types";
import { shallowEqual } from "./shallow-equal";

/** Returned by `subscribe()`, call to disconnect the listener. */
export type Unsubscribe = () => void;

/** The listener type for `subscribe()`, takes the current state and previous state as parameters. */
export type Listener<T> = (state: T, previous: T) => any;

/** Used by `select()` to check if two objects are equivalent. */
export type EqualityFn<T> = (a: T, b: T) => boolean;

/** A function passed to `select()` to pick a subset of the state to track. */
export type SelectFn<T, K> = (state: T) => K;

/** The function passed into `create` to initialize a store. This function is given the Store as its only parameter and must return the initial state for the store. */
export type StateCreator<T> = (store: IStore<T>) => T;

/** A function that can be passed to `set()` to transform the current state to a new state. */
export type Producer<T> = (state: T) => Partial<T>;

/** The parameter type for `set()`, which allows you to either pass in a partial that will be merged with the current state or a function that will produce the next state. */
export type PartialOrProducer<T> = Partial<T> | Producer<T>;

/**
 * A reactive store
 *
 * Typically created via `create()`
 */
export interface IStore<S> {
    /** Update the current state */
    set: (partial: PartialOrProducer<S>) => void;
    /** Get the current state */
    get: () => S;
    /** Get the initial state returned by the function passed into `create()` */
    getInitial: () => S;
    /** Subscribe to changes to this store's state */
    subscribe: (listener: Listener<S>) => Unsubscribe;
    /** Create a `Selector` for this store, this is an alias to the top-level `select()` creator. */
    select: SelectorFactory<S>;
    /** Automatically generated property selectors, These cut down on ceremony when using select() to grab single fields.
     *
     * They're named `leaves` as a play on words, with `select()` producing a "subtree" of the store, then a selector of a single property is a "leaf".
     */
    leaves: AutoSelectors<S>;
}

/**
 * A selector plucks a subset of a `Store`'s state
 *
 * Typically created by `IStore.select()` or the `select()` function.
 * This can be useful for optimizing rendering and other reactions to the state.
 */
export interface ISelector<K> extends IDisposable {
    /** Get the current selected state */
    get: () => K;
    /** Subscribe to changes to the selected state */
    subscribe: (listener: Listener<K>) => Unsubscribe;
    /** Disconnect this selector and ignore any future changes */
    dispose: () => void;
}

export type SelectorFactory<S> = <K>(selectFn: SelectFn<S, K>, equalityFn?: EqualityFn<K>) => ISelector<K>;
export type AutoSelectorFactory<V> = (equalityFn?: EqualityFn<V>) => ISelector<V>;
export type AutoSelectors<S> = {
    [K in keyof OnlyStringProperties<S>]: AutoSelectorFactory<S[K]>;
};
type OnlyStringProperties<S> = {
    [K in keyof S as K extends string ? K : never]: S[K];
};

/**
 * Creates a new reactive store given a `creator`.
 *
 * The `creator` acts as a recipe for the state- it gets an `IStore` instance
 * and should return the initial state for the store. The creator can use the
 * Store's `get()`, `set()`, etc. methods to implement actions, getters, and
 * other functionality as needed.
 *
 * @example
 * ```ts
 * type CounterState = {
 *     count: number;
 *     increase: () => void;
 * }
 *
 * const counterStore = create<CounterState>(({set}) => {
 *      return {
 *          count: 0,
 *          increase: () => set(({count}) => ({count: count + 1})),
 *      }
 * });
 * ```
 *
 * Refs:
 * - https://github.com/pmndrs/zustand/blob/main/src/vanilla.ts
 */
export function create<S extends object>(creator: StateCreator<S>): IStore<S> {
    type StoreS = IStore<S>;
    const emitter = new Emitter<StateChangeEventData<S>>();
    let state: S;

    const selectorFactory = ((selectFn, equalityFn) => {
        return select(store, selectFn, equalityFn);
    }) as SelectorFactory<S>;

    const leaves = {} as AutoSelectors<S>;

    const store = {
        get: () => state,
        getInitial: () => initialState,
        set: (partial) => {
            const nextState = isFunction(partial) ? partial(state) : partial;

            if (Object.is(state, nextState)) {
                return;
            }

            const previousState = state;
            state = Object.assign({}, state, nextState);

            emitter.fire({ state: state, previous: previousState });
        },
        subscribe: (listener) => {
            return attachStateChangeListener(emitter.event, listener);
        },
        select: selectorFactory,
        leaves,
    } satisfies StoreS;

    const initialState: S = (state = creator(store));

    // Generate property selectors
    Object.assign(
        leaves,
        mapValues(initialState, (_, key) => {
            return ((equalityFn) => store.select((s) => s[key], equalityFn)) as AutoSelectorFactory<unknown>;
        }) as AutoSelectors<S>,
    );

    return store;
}

/**
 * Creates a new selector for the given store.
 *
 * The selector calls the given `selectFn` to pluck a subset of the store's state. This subset is then observed for
 * changes. Calling `get()` grabs the most recent selected state and `subscribe()` can be used to listen to changes that
 * affect the selection.
 *
 * When selectors are no longer in use, you should dispose them with `dispose()` to detach their subscribers from the
 * store.
 *
 * Refs:
 * - https://github.com/pmndrs/zustand#using-subscribe-with-selector
 * - https://github.com/pmndrs/zustand/blob/main/src/middleware/subscribeWithSelector.ts
 */
export function select<S, K>(store: IStore<S>, selectFn: SelectFn<S, K>, equalityFn?: EqualityFn<K>): ISelector<K> {
    const equals = equalityFn ?? shallowEqual;
    const emitter = new Emitter<StateChangeEventData<K>>();
    let currentSlice = selectFn(store.get());

    const dispose = store.subscribe((state, previous) => {
        const nextSlice = selectFn(state);
        if (equals(currentSlice, nextSlice)) {
            return;
        }
        const previousSlice = currentSlice;
        currentSlice = nextSlice;
        emitter.fire({ state: nextSlice, previous: previousSlice });
    });

    const subscribe = (listener: Listener<K>) => {
        return attachStateChangeListener(emitter.event, listener);
    };

    return {
        get: () => currentSlice,
        subscribe,
        dispose,
    };
}

/** (internal) event data for subscribers used by `Emitter`. */
type StateChangeEventData<T> = { state: T; previous: T };

/** (internal) helper for adding event listeners for state change events */
function attachStateChangeListener<T>(event: Event<StateChangeEventData<T>>, listener: (state: T, previous: T) => any) {
    const disposer = event(({ state, previous }) => {
        listener(state, previous);
    });
    return disposer.dispose;
}
