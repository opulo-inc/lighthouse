/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { type IStore } from "@glimmer/common/store";
import { externalState } from "./external-state";

/**
 * Creates a Lit reactive state property that's attached to a Store's state.
 *
 * The passed in path can be used to selectively pluck subproperties from the
 * Store's state. The element will be updated when the store's state is changed.
 */

export function useStore<T>(store: IStore<T>, path?: string) {
    return externalState<T>(
        {
            get() {
                return store.state;
            },
            subscribe: (listener) =>
                store.onStateChange(({ value, changedKeys }) => {
                    listener({ state: value, changedKeys });
                }),
        },
        path,
    );
}
