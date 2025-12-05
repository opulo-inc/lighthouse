/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import { createActivityStore } from "../../stores/framework";

import type { CheckMechanicalHome } from "./schema";

export type Store = CheckMechanicalHome & {
    busy: boolean;
};

const activityStore = createActivityStore<CheckMechanicalHome>("check_mechanical_home");

export const store = create<Store>(({ set }) => {
    activityStore.subscribe(({ state, meta: { running_action } }) => {
        set({ ...state, busy: !!running_action });
    });

    return {
        state: "initial",
        is_optional: false,
        was_skipped: false,
        result: null,
        busy: false,
    };
});

export async function prepare() {
    return await activityStore.get().run<void>("prepare");
}
export async function home() {
    return await activityStore.get().run<void>("home");
}
export async function confirm() {
    return await activityStore.get().run<void>("confirm");
}
export async function skip() {
    return await activityStore.get().run<void>("skip");
}
export async function cancel() {
    return await activityStore.get().run<void>("cancel");
}
