/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import { createActivityStore } from "../../stores/framework";

import type { CheckBoard } from "./schema";

export type Store = CheckBoard & {
    busy: boolean;
};

const activityStore = createActivityStore<CheckBoard>("check_board");

export const store = create<Store>(({ set }) => {
    activityStore.subscribe(({ state, meta: { running_action } }) => {
        set({
            ...state,
            busy: !!running_action,
        });
    });

    return {
        name: "",
        position: [0, 0],
        rotation: 0,
        state: "initial",
        current_check_fiducial: null,
        check_fiducials: [],
        is_optional: false,
        is_all_checks_done: false,
        is_ready_for_flight: false,
        has_calculated_pose: false,
        was_started: false,
        was_completed: false,
        was_skipped: false,
        was_cancelled: false,
        is_done: false,
        busy: false,
    };
});

export const actions = {
    async startCheckingFiducials(): Promise<void> {
        return await activityStore.get().run("start_checking_fiducials");
    },

    async confirm(): Promise<void> {
        return await activityStore.get().run("confirm");
    },

    async skip(): Promise<void> {
        return await activityStore.get().run("skip");
    },

    async cancel(): Promise<void> {
        return await activityStore.get().run("cancel");
    },
};
