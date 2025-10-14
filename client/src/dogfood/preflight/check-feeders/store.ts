/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import { createActivityStore } from "../../stores/framework";
import type { FeederSummary } from "../common/feeders";

export { type FeederSummary };

export type CheckFeedersState = "initial" | "preparing" | "prepared" | "checking" | "skipped" | "completed";
export type CheckFeeders = {
    state: CheckFeedersState;
    feeders: Record<string, FeederSummary>;
};

export type Store = CheckFeeders & {
    busy: boolean;
    prepare: () => Promise<void>;
    start: () => Promise<void>;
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
        feeders: {},
        busy: false,
        prepare: async () => await run("prepare"),
        start: async () => await run("start"),
        skip: async () => await run("skip"),
        cancel: async () => await run("cancel"),
    };
});
