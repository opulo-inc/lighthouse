/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { MixinBase, MixinReturn } from "./mixin";

/**
 * Mixin for CustomElements that use ElementInternals
 *
 * References:
 * - https://developer.mozilla.org/en-US/docs/Web/API/ElementInternals
 * - https://github.com/material-components/material-web/blob/b73792a37e84a5fa78d9e91dee4a1931a0e0b36d/labs/behaviors/element-internals.ts
 */

/** Symbol for access to an element's internals.
 *
 * Used to avoid any collision with a property named "internals".
 */
export const internals = Symbol("internals");
export const privateInternals = Symbol("internals");

/**
 * Mixin that adds ElementInternals
 */
export const WithElementInternals = <T extends MixinBase>(superClass: T) => {
    class HasElementInternals extends superClass {
        public get [internals](): ElementInternals {
            /* This is done this way so that it works during the construction of
            ReactiveElement. */
            if (!this[privateInternals]) {
                this[privateInternals] = this.attachInternals();
            }
            return this[privateInternals];
        }

        [privateInternals]?: ElementInternals;
    }

    return HasElementInternals as MixinReturn<T, HasElementInternals>;
};
