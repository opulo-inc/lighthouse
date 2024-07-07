/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { type IStore, type StateCreator } from "./store";

export type Combined<A, B> = Omit<A, keyof B> & B;

/**
 * A helper for combining two stores.
 *
 * Given two store creators, this will return a new store creator that, when passed to `create()`, will:
 * - Invoke both creators in sequence
 * - Return the combined initial state from the creators
 *
 * This could be done without the helper, as the implementation here is quite simple, but the benefit of using the
 * helper is that it can figure out the combined type for the state and stores.
 *
 */
export function combine<A, B>(one: StateCreator<A>, two: StateCreator<B>): StateCreator<Combined<A, B>> {
    type ParamsA = Parameters<typeof one>;
    type ParamsB = Parameters<typeof two>;
    type StateAB = Combined<A, B>;
    type StoreAB = IStore<StateAB>;
    return (...args: [StoreAB]): StateAB => ({
        ...one(...(args as unknown as ParamsA)),
        ...two(...(args as ParamsB)),
    });
}
