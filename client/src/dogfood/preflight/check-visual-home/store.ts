/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import type { Vec2 } from "@glimmer/dogfood/common/geometry";

import { createActivityStore } from "../../stores/framework";
import { emptyJoggerXY, type JoggerXY } from "../common/jogger";
import {
    emptyFiducial,
    type Fiducial,
    type FiducialMeasureOptions,
    type FiducialMeasureResult,
} from "../common/measure-fiducial-workflow";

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
    pending: Fiducial;
    result: FiducialMeasureResult | null;
    jogger: JoggerXY;
};

export type Store = CheckVisualHome & {
    busy: boolean;
    lastActionWasMeasure: boolean;
    prepare: () => Promise<void>;
    measure: () => Promise<void>;
    adjustOptions: (options: FiducialMeasureOptions) => Promise<void>;
    adjustPosition: (xy: Vec2) => Promise<void>;
    confirm: () => Promise<void>;
    skip: () => Promise<void>;
    cancel: () => Promise<void>;
};

export const store = create<Store>(({ set }) => {
    const activity = createActivityStore<CheckVisualHome>("check_visual_home");
    const { run } = activity.get();

    activity.subscribe(({ state, running_action, completed_action }) => {
        set({
            ...state,
            busy: !!running_action,
            lastActionWasMeasure: completed_action?.name == "measure",
        });
    });

    return {
        state: "initial",
        result: null,
        pending: emptyFiducial(),
        jogger: emptyJoggerXY(),

        busy: false,
        lastActionWasMeasure: false,

        prepare: async () => await run("prepare"),
        measure: async () => await run("measure"),
        adjustOptions: async (options: FiducialMeasureOptions) => await run("adjust_options", { options }),
        adjustPosition: async (xy: Vec2) => await run("adjust_position", { xy }),
        confirm: async () => await run("confirm"),
        skip: async () => await run("skip"),
        cancel: async () => await run("cancel"),
    };
});
