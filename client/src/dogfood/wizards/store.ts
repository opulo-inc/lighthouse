/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/rpc/controller";

import type { Step, Wizard, Wizards } from "./schema";
export type { Step, Wizard, Wizards };

const { store, query, mutate } = create<Wizards>("wizards", {
    current: null,
    previous: null,
});

export { store };

export const selectors = {
    current: store.leaves.current,
    currentStep: store.select(({ current }) => current?.current_step ?? null),
    previous: store.leaves.previous,
};

export const actions = {
    async get() {
        return await query<Wizards>("get");
    },
    async cancel() {
        return await mutate("cancel");
    },
};
