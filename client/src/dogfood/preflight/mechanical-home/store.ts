/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/dogfood/stores/remote";

import type { Check } from "./schema";

const { store, query, mutate, isBusy } = create<Check>("preflight.mechanical_home", {
    state: "initial",
    is_optional: false,
    result: null,
    is_done: false,
    outcome: "not_done",
});

export { isBusy, store };

export const actions = {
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
};
