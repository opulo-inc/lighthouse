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
        result: null,
        was_started: false,
        was_completed: false,
        was_skipped: false,
        was_cancelled: false,
        is_done: false,
        busy: false,
    };
});

export const actions = {
    async prepare() {
        return await activityStore.get().run<void>("prepare");
    },
    async home() {
        return await activityStore.get().run<void>("home");
    },
    async confirm() {
        return await activityStore.get().run<void>("confirm");
    },
    async skip() {
        return await activityStore.get().run<void>("skip");
    },
    async cancel() {
        return await activityStore.get().run<void>("cancel");
    },
};
