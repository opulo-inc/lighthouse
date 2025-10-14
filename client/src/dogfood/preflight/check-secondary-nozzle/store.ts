/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import { createActivityStore } from "../../stores/framework";
import { emptyJoggerXY, type JoggerXY } from "../common/jogger";
import type { MeasureError, MeasureResult } from "../common/measurement";
import {
    emptyPendingNozzleXY,
    type MeasureNozzleXYOptions,
    type NozzleXY,
    type PendingNozzleXY,
} from "../common/nozzles";

export { emptyPendingNozzleXY };
export type { MeasureError, MeasureNozzleXYOptions, MeasureResult, NozzleXY, PendingNozzleXY };

export type CheckSecondaryNozzleState = "initial" | "pending" | "measuring" | "measured" | "confirmed" | "skipped";
export type CheckSecondaryNozzle = {
    name: string;
    state: CheckSecondaryNozzleState;
    pending: PendingNozzleXY;
    result: MeasureResult | null;
    jogger: JoggerXY;
};

export type Store = CheckSecondaryNozzle & {
    busy: boolean;
    lastActionWasMeasure: boolean;
    start: () => Promise<void>;
    measure: () => Promise<void>;
    adjustOptions: (options: MeasureNozzleXYOptions) => Promise<void>;
    adjustPosition: (xy: Vec2) => Promise<void>;
    confirm: () => Promise<void>;
    skip: () => Promise<void>;
    cancel: () => Promise<void>;
};

export const store = create<Store>(({ set }) => {
    const activity = createActivityStore<CheckSecondaryNozzle>("check_secondary_nozzle");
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
        name: "",
        pending: emptyPendingNozzleXY(),
        result: null,
        jogger: emptyJoggerXY(),

        busy: false,
        lastActionWasMeasure: false,

        start: async () => await run("start"),
        measure: async () => await run("measure"),
        adjustOptions: async (options) => await run("adjust_options", { options }),
        adjustPosition: async (xy) => await run("adjust_position", { xy }),
        confirm: async () => await run("confirm"),
        skip: async () => await run("skip"),
        cancel: async () => await run("cancel"),
    };
});
