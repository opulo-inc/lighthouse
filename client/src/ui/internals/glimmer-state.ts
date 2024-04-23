/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { externalState } from "../../base/lit/external-state";
import { getGlimmer } from "../../core/globals";
import { GlimmerState } from "../../core/state";

/**
 * Creates a reactive state property that's attached to Glimmer's global state.
 *
 * The passed in path can be used to access nested properties on the GlimmerState
 * object.
 */
export function glimmerState(path: string) {
    return externalState<GlimmerState>(path, {
        get() {
            return getGlimmer().state;
        },
        subscribe: (listener) => getGlimmer().onStateChange(listener),
    });
}
