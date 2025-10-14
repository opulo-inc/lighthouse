/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import type { Vec2 } from "@glimmer/dogfood/common/geometry";

import { createActivityStore } from "../../stores/framework";
import { emptyMeasureFiducialOptions, type MeasureFiducialOptions } from "../common/fiducials";
import { emptyPendingVisualHome, type PendingVisualHome } from "../common/home";
import { emptyJoggerXY, type JoggerXY } from "../common/jogger";
import type { MeasureError, MeasureResult } from "../common/measurement";

export { emptyMeasureFiducialOptions, emptyPendingVisualHome };
export type { MeasureError, MeasureFiducialOptions, MeasureResult, PendingVisualHome };

export type CheckVisualHomeState =
    | "initial"
    | "preparing"
    | "pending"
    | "measuring"
    | "measured"
    | "confirmed"
    | "skipped";

export type CheckVisualHome = {
    state: CheckVisualHomeState;
    pending: PendingVisualHome;
    result: MeasureResult | null;
    jogger: JoggerXY;
};

export type Store = CheckVisualHome & {
    busy: boolean;
    lastActionWasMeasure: boolean;
    prepare: () => Promise<void>;
    measure: () => Promise<void>;
    adjustOptions: (options: MeasureFiducialOptions) => Promise<void>;
    adjustPosition: (xy: Vec2) => Promise<void>;
    confirm: () => Promise<void>;
    skip: () => Promise<void>;
    cancel: () => Promise<void>;
};

export const store = create<Store>(({ set }) => {
    const activity = createActivityStore<CheckVisualHome>("check_visual_home");
    const { run } = activity.get();

    activity.subscribe(({ state, meta: { running_action, completed_action } }) => {
        set({
            ...state,
            busy: !!running_action,
            lastActionWasMeasure: completed_action?.name == "measure",
        });
    });

    return {
        state: "initial",
        result: null,
        pending: emptyPendingVisualHome(),
        jogger: emptyJoggerXY(),

        busy: false,
        lastActionWasMeasure: false,

        prepare: async () => await run("prepare"),
        measure: async () => await run("measure"),
        adjustOptions: async (options) => await run("adjust_options", { options }),
        adjustPosition: async (xy) => await run("adjust_position", { xy }),
        confirm: async () => await run("confirm"),
        skip: async () => await run("skip"),
        cancel: async () => await run("cancel"),
    };
});
