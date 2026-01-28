/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { createHostStore } from "@glimmer/dogfood/stores";

import type { Check } from "./schema";

const { store, call } = createHostStore<Check>("preflight.mechanical_home", {
    state: "initial",
    is_optional: false,
    result: null,
    is_done: false,
    outcome: "not_done",
});

export { store };

export const actions = {
    async get() {
        return await call<Check>("get");
    },
    async prepare() {
        await call("prepare");
    },
    async home() {
        await call("home");
    },
    async confirm() {
        await call("confirm");
    },
    async skip() {
        await call("skip");
    },
};
