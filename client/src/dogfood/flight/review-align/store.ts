/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";
import { emptyJoggerXYR, type JoggerXYR, type XYR } from "@glimmer/dogfood/preflight/common/jogger";
import { createActivityStore } from "@glimmer/dogfood/stores/framework";
import {
    emptyDetectionOptions,
    emptyPlacementSummary,
    type DetectionOptions,
    type PlacementSummary,
} from "../common/placement-summary";

export type ReviewAlign = {
    placement: PlacementSummary;
    detection_options: DetectionOptions;
    jogger: JoggerXYR;
    did_adjust_detection_options: boolean;
    did_adjust_alignment: boolean;
};

export type Store = ReviewAlign & {
    busy: boolean;

    resume: () => Promise<void>;
    stepOut: () => Promise<void>;
    retryFeedAndPick: () => Promise<void>;
    retryPick: () => Promise<void>;
    retryAlign: () => Promise<void>;
    adjustDetectionOptions: (options: DetectionOptions) => Promise<void>;
    adjustAlignment: (xyr: XYR) => Promise<void>;
    confirmAlignment: () => Promise<void>;
    cancelPlacement: () => Promise<void>;
};

export const store = create<Store>(({ get, set }) => {
    const activity = createActivityStore<ReviewAlign>("review_align");
    const { run } = activity.get();

    activity.subscribe(({ state, meta: { running_action } }) => set({ ...state, busy: !!running_action }));

    return {
        placement: emptyPlacementSummary(),
        detection_options: emptyDetectionOptions(),
        jogger: emptyJoggerXYR(),
        did_adjust_detection_options: false,
        did_adjust_alignment: false,

        busy: false,

        resume: () => run("resume"),
        stepOut: () => run("step_out"),
        retryFeedAndPick: () => run("retry_feed_and_pick"),
        retryPick: () => run("retry_pick"),
        retryAlign: () => run("retry_align"),
        adjustDetectionOptions: (options) => run("adjust_detection_options", { options }),
        adjustAlignment: (xyr) => run("adjust_alignment", { xyr }),
        confirmAlignment: () => run("confirm_alignment"),
        cancelPlacement: () => run("cancel_placement"),
    };
});
