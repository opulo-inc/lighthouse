/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/rpc/controller";

import createMechanicalHomeStore from "../../checks/mechanical-home/store";
import createVisualHomeStore from "../../checks/visual-home/store";
import type { Preflight, Step } from "./schema";
export type { Preflight, Step };

const { store, query, mutate } = create<Preflight>("preflight", {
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
        return await query<Preflight>("get");
    },
    async cancel() {
        return await mutate("cancel");
    },
};

export const mechanicalHomeStore = createMechanicalHomeStore("preflight/mechanical_home");
export const visualHomeStore = createVisualHomeStore("preflight/visual_home");
