/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";
import type { Vec3 } from "@glimmer/dogfood/common/geometry";
import { emptyJoggerXYZ, type JoggerXYZ } from "@glimmer/dogfood/preflight/common/jogger";
import { createActivityStore } from "@glimmer/dogfood/stores/framework";
import { emptyPlacementSummary, type PlacementSummary } from "../common/placement-summary";

export type ReviewPick = {
    placement: PlacementSummary;
    jogger: JoggerXYZ;
    is_vacuum_enabled: boolean;
    did_adjust_position: boolean;
    did_discard: boolean;
};

export type Store = ReviewPick & {
    busy: boolean;

    resume: () => Promise<void>;
    stepOut: () => Promise<void>;
    retryFeedAndPick: () => Promise<void>;
    retryPick: () => Promise<void>;
    discard: () => Promise<void>;
    moveToPickPosition: () => Promise<void>;
    setVacuumEnabled: (enabled: boolean) => Promise<void>;
    adjustPosition: (xyz: Vec3) => Promise<void>;
    confirmPick: () => Promise<void>;
    cancelPlacement: () => Promise<void>;
};

export const store = create<Store>(({ get, set }) => {
    const activity = createActivityStore<ReviewPick>("review_pick");
    const { run } = activity.get();

    activity.subscribe(({ state, meta: { running_action } }) => set({ ...state, busy: !!running_action }));

    return {
        placement: emptyPlacementSummary(),
        jogger: emptyJoggerXYZ(),
        is_vacuum_enabled: false,
        did_adjust_position: false,
        did_discard: false,

        busy: false,

        resume: () => run("resume"),
        stepOut: () => run("step_out"),
        retryFeedAndPick: () => run("retry_feed_and_pick"),
        retryPick: () => run("retry_pick"),
        discard: () => run("discard"),
        moveToPickPosition: () => run("move_to_pick_position"),
        setVacuumEnabled: (enabled) => run("set_vacuum_enabled", { enabled }),
        adjustPosition: (xyz: Vec3) => run("adjust_position", { xyz }),
        confirmPick: () => run("confirm_pick"),
        cancelPlacement: () => run("cancel_placement"),
    };
});
