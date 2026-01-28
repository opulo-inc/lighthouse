/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { createHostStore } from "@glimmer/dogfood/stores";

import type { Preflight, Step } from "./schema";
export type { Preflight, Step };

const { store, call } = createHostStore<Preflight>("preflight", {
    current_step: null,
    steps: [],
    outcome: "not_done",
    is_cancelled: false,
    is_completed: false,
    is_done: false,
});

export { store };

export const actions = {
    async get() {
        return await call<Preflight>("get");
    },
    async cancel() {
        return await call("cancel");
    },
};
