/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import type { Vec3 } from "@glimmer/dogfood/common/geometry";

import { createActivityStore } from "../../stores/framework";
import { emptyJoggerXYZ, type JoggerXYZ } from "../common/jogger";
import { emptyCheckFeeder, type CheckFeeder } from "./schema";

export type CheckFeederActivity = {
    feeder: CheckFeeder;
    jogger: JoggerXYZ;
};

export type Store = CheckFeederActivity & {
    busy: boolean;
    checkPresence: () => Promise<void>;
    checkPickXYZ: () => Promise<void>;
    adjustPickXYZ: (xyz: Vec3) => Promise<void>;
    confirmPickXYZ: () => Promise<void>;
    skip: () => Promise<void>;
    cancel: () => Promise<void>;
};

export const store = create<Store>(({ set }) => {
    const activity = createActivityStore<CheckFeeder>("check_feeder");
    const { run } = activity.get();

    activity.subscribe(({ state, meta: { running_action, completed_action } }) => {
        set({
            ...state,
            busy: !!running_action,
        });
    });

    return {
        feeder: emptyCheckFeeder(),
        jogger: emptyJoggerXYZ(),

        busy: false,

        checkPresence: async () => await run("check_presence"),
        checkPickXYZ: async () => await run("confirm_present"),
        adjustPickXYZ: async (xyz: Vec3) => await run("adjust_position", { xyz }),
        confirmPickXYZ: async () => await run("confirm_position"),
        skip: async () => await run("skip"),
        cancel: async () => await run("cancel"),
    };
});
