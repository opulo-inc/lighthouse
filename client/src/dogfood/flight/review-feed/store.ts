/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";
import { createActivityStore } from "@glimmer/dogfood/stores/framework";
import { emptyPlacementSummary, type PlacementSummary } from "../common/placement-summary";

export type ReviewFeed = {
    placement: PlacementSummary;
};

export type Store = ReviewFeed & {
    busy: boolean;

    resume: () => Promise<void>;
    stepOut: () => Promise<void>;
    retryFeed: () => Promise<void>;
    cancelPlacement: () => Promise<void>;
};

export const store = create<Store>(({ get, set }) => {
    const activity = createActivityStore<ReviewFeed>("review_feed");
    const { run } = activity.get();

    activity.subscribe(({ state, meta: { running_action } }) => set({ ...state, busy: !!running_action }));

    return {
        placement: emptyPlacementSummary(),

        busy: false,

        resume: () => run("resume"),
        stepOut: () => run("step_out"),
        retryFeed: () => run("retry_feed"),
        cancelPlacement: () => run("cancel_placement"),
    };
});
