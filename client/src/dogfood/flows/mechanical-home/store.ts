/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create as _create } from "@glimmer/rpc/controller";

import { type Flow } from "./schema";
export { type Flow };

const { store, query, mutate, isBusy } = _create<Flow>("flows.mechanical_home", {
    state: "initial",
    is_optional: false,
    home_result: null,
    outcome: "not_done",
});

export { isBusy, store };

export const actions = {
    async get() {
        return await query<Flow>("get");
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
