/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import { createActivityStore } from "../../stores/framework";
import type { CheckFeeders } from "./schema";

export type CheckFeedersActivity = CheckFeeders;

export type Store = CheckFeedersActivity & {
    busy: boolean;
    prepare: () => Promise<void>;
    startChecking: () => Promise<void>;
    confirm: () => Promise<void>;
    skip: () => Promise<void>;
    cancel: () => Promise<void>;
};

export const store = create<Store>(({ set }) => {
    const activity = createActivityStore<CheckFeeders>("check_feeders");
    const { run } = activity.get();

    activity.subscribe(({ state, meta: { running_action } }) => {
        set({
            ...state,
            busy: !!running_action,
        });
    });

    return {
        state: "initial",
        current_check: null,
        checks: [],
        was_skipped: false,
        is_optional: false,
        is_all_checks_done: false,
        is_ready_for_flight: false,
        busy: false,
        prepare: async () => await run("prepare"),
        startChecking: async () => await run("start_checking"),
        confirm: async () => await run("confirm"),
        skip: async () => await run("skip"),
        cancel: async () => await run("cancel"),
    };
});
