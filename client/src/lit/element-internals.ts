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

/** Symbol for access to an element's internals. */
export const internals = Symbol("internals");

/**
 * Interface add-in for element with ElementInternals.
 *
 * The ElementInternals are accessed via the `internals` symbol to avoid namespace collisions.
 *
 * Example:
 *
 * ```
 * import {internals} from "element-internals";
 *
 * ...
 *
 * const form = this[internals].form;
 * ```
 */
export interface HasElementInternals {
    [internals]: ElementInternals;
}

const privateInternals = Symbol("internals");

/**
 * Mixin that adds ElementInternals
 */
export const HasElementInternals = <T extends MixinBase>(superClass: T): MixinReturn<T, HasElementInternals> => {
    class HasElementInternals extends superClass {
        public get [internals](): ElementInternals {
            // Lazily calls `attachInternals()` for two reasons:
            // - `ReactiveElement`'s constructor may try to access this via methods like `requestUpdate()`.
            // - `attachInternals()` can only be called once per element, so this defers it until it's actually needed.
            if (!this[privateInternals]) {
                this[privateInternals] = this.attachInternals();
            }
            return this[privateInternals];
        }

        [privateInternals]?: ElementInternals;
    }

    return HasElementInternals;
};
