/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create as _create } from "@glimmer/rpc/controller";

import type { Check } from "./schema";

export default function create(name: string) {
    const { store, query, mutate, isBusy } = _create<Check>(name, {
        state: "initial",
        is_optional: false,
        result: null,
        is_done: false,
        outcome: "not_done",
    });

    return {
        store,
        isBusy,
        actions: {
            async get() {
                return await query<Check>("get");
            },
            async prepare() {
                await mutate("prepare");
            },
            async home() {
                await mutate("home");
            },
            async confirm() {
                await mutate("confirm");
            },
            async skip() {
                await mutate("skip");
            },
        },
    };
}

export type Store = ReturnType<typeof create>;
