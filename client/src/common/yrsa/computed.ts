/*
 * Copyright (c) 2026 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { type ISelector, create } from "./store";

type SelectorValues<S extends ISelector<unknown>[]> = {
    [K in keyof S]: S[K] extends ISelector<infer T> ? T : never;
};

/**
 * A simple helper for combining two selectors from unrelated stores into a single computed value.
 *
 * NOTE: This should only be used when you need to combine values from multiple stores. If you just need to compute a
 * value based on a single store, just use a regular selector and compute the value in the selector function.
 *
 * TODO: This likely leaks listeners when created dynamically, we should add a `dispose()` method to the returned
 * selector that unsubscribes from all the input selectors, if that ever becomes an issue.
 */
export function computed<S extends ISelector<unknown>[], R>(
    selectors: [...S],
    fn: (args: SelectorValues<S>) => R,
): ISelector<R> {
    const compute = () => {
        const args = selectors.map((s) => s.get()) as SelectorValues<S>;
        return fn(args);
    };

    const store = create(() => ({
        value: compute(),
    }));

    for (const selector of selectors) {
        selector.subscribe(() => {
            store.set({ value: compute() });
        });
    }

    return store.leaves.value();
}
