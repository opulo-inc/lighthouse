/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * Helper for watching reactive properties (@property) or internal state (@state)
 * and calling a callback.
 *
 * Adapted from Shoelace:
 * - https://github.com/shoelace-style/shoelace/blob/64996b2d3512a13d2ec68146fb92164d03e07e6a/src/internal/watch.ts
 */

import type { LitElement } from "lit";

type UpdateHandler = (prev?: unknown, next?: unknown) => void;

type NonUndefined<A> = A extends undefined ? never : A;

type UpdateHandlerFunctionKeys<T extends object> = {
    [K in keyof T]-?: NonUndefined<T[K]> extends UpdateHandler ? K : never;
}[keyof T];

interface WatchOptions {
    /**
     * If true, will only start watching after the initial update/render
     */
    waitUntilFirstUpdate?: boolean;
}

/**
 * Runs when observed properties (@property, @state) change.
 *
 * This runs *before* but before the component updates, so it's useful for
 * *reacting* to property changes, for example, setting multiple attributes
 * based on the value of a single one.
 *
 * To wait for an update to complete after a change occurs, use
 * `await this.updateComplete`.
 *
 * To start watching after the initial render, pass in `{ waitUntilFirstUpdate: true }`
 * or use `this.hasUpdated` in the handler.
 *
 * Example:
 *
 * @watch('propName')
 * handlePropChange(oldValue, newValue) {
 *   ...
 * }
 */
export function watch(propertyName: string | string[], options?: WatchOptions) {
    const resolvedOptions: Required<WatchOptions> = {
        waitUntilFirstUpdate: false,
        ...options,
    };

    return <ElemClass extends LitElement>(
        proto: ElemClass,
        decoratedFnName: UpdateHandlerFunctionKeys<ElemClass>,
    ) => {
        // @ts-expect-error - update is a protected property
        const { update } = proto;
        const watchedProperties = Array.isArray(propertyName)
            ? propertyName
            : [propertyName];

        // @ts-expect-error - update is a protected property
        proto.update = function (
            this: ElemClass,
            changedProps: Map<keyof ElemClass, ElemClass[keyof ElemClass]>,
        ) {
            watchedProperties.forEach((property) => {
                const key = property as keyof ElemClass;
                if (changedProps.has(key)) {
                    const oldValue = changedProps.get(key);
                    const newValue = this[key];

                    if (oldValue !== newValue) {
                        if (
                            !resolvedOptions.waitUntilFirstUpdate ||
                            this.hasUpdated
                        ) {
                            (this[decoratedFnName] as unknown as UpdateHandler)(
                                oldValue,
                                newValue,
                            );
                        }
                    }
                }
            });

            update.call(this, changedProps);
        };
    };
}
