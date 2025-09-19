/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import type { Vec3 } from "@glimmer/dogfood/common/geometry";

import { createActivityStore } from "../../stores/framework";
import { emptyFeeder, isPresentFeeder, type Feeder, type PresentFeeder } from "../common/feeders";
import { emptyJoggerXYZ, type JoggerXYZ } from "../common/jogger";

export { isPresentFeeder, type Feeder, type PresentFeeder };

export type CheckFeederState =
    | "initial"
    | "checking_presence"
    | "not_present"
    | "present"
    | "pending"
    | "confirmed"
    | "skipped";

export type CheckFeeder = {
    state: CheckFeederState;
    initial: Feeder;
    present: PresentFeeder | null;
    jogger: JoggerXYZ;
};

export type Store = CheckFeeder & {
    busy: boolean;
    start: () => Promise<void>;
    checkPresence: () => Promise<void>;
    confirmPresent: () => Promise<void>;
    adjustPosition: (xyz: Vec3) => Promise<void>;
    confirmPosition: () => Promise<void>;
    skip: () => Promise<void>;
    cancel: () => Promise<void>;
};

export const store = create<Store>(({ set }) => {
    const activity = createActivityStore<CheckFeeder>("check_feeder");
    const { run } = activity.get();

    activity.subscribe(({ state, running_action, completed_action }) => {
        set({
            ...state,
            busy: !!running_action,
        });
    });

    return {
        state: "initial",
        initial: emptyFeeder(),
        present: null,
        jogger: emptyJoggerXYZ(),

        busy: false,

        start: async () => await run("start"),
        checkPresence: async () => await run("check_presence"),
        confirmPresent: async () => await run("confirm_present"),
        adjustPosition: async (xyz: Vec3) => await run("adjust_position", { xyz }),
        confirmPosition: async () => await run("confirm_position"),
        skip: async () => await run("skip"),
        cancel: async () => await run("cancel"),
    };
});
