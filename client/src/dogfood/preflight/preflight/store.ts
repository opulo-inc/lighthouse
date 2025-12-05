/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import { createActivityStore } from "../../stores/framework";

import type { Preflight, StepRecord } from "./schema";

export type { Preflight, StepRecord };

export type Store = Preflight;

const activityStore = createActivityStore<Preflight>("preflight");

export const store = create<Store>(({ get, set }) => {
    activityStore.subscribe(({ state }) => set({ ...state }));

    return {
        current_step: null,
        steps: [],
    };
});
