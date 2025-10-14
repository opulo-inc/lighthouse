/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import type { Vec3 } from "@glimmer/dogfood/common/geometry";
import { createActivityStore } from "../../stores/framework";
import { emptyJoggerXYZ, type JoggerXYZ } from "../common/jogger";
import { emptyNozzleXYZ, emptyPendingNozzleXYZ, type NozzleXYZ, type PendingNozzleXYZ } from "../common/nozzles";

export { emptyJoggerXYZ, emptyNozzleXYZ, emptyPendingNozzleXYZ };
export type { JoggerXYZ, NozzleXYZ, PendingNozzleXYZ };

export type CheckPrimaryNozzleState = "initial" | "preparing" | "pending" | "confirmed" | "skipped";

export type CheckPrimaryNozzle = {
    name: string;
    state: CheckPrimaryNozzleState;
    pending: PendingNozzleXYZ;
    jogger: JoggerXYZ;
};

export type Store = CheckPrimaryNozzle & {
    busy: boolean;
    start: () => Promise<void>;
    adjustPosition: (xyz: Vec3) => Promise<void>;
    confirm: () => Promise<void>;
    skip: () => Promise<void>;
    cancel: () => Promise<void>;
};

export const store = create<Store>(({ set }) => {
    const activity = createActivityStore<CheckPrimaryNozzle>("check_primary_nozzle");
    const { run } = activity.get();

    activity.subscribe(({ state, meta: { running_action } }) => {
        set({
            ...state,
            busy: !!running_action,
        });
    });

    return {
        state: "initial",
        name: "",
        pending: emptyPendingNozzleXYZ(),
        jogger: emptyJoggerXYZ(),

        busy: false,

        start: async () => await run("start"),
        adjustPosition: async (xyz: Vec3) => await run("adjust_position", { xyz }),
        confirm: async () => await run("confirm"),
        skip: async () => await run("skip"),
        cancel: async () => await run("cancel"),
    };
});
