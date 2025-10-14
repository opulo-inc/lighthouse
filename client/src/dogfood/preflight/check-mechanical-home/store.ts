/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import type { Result } from "@glimmer/dogfood/common/result";

import { createActivityStore } from "../../stores/framework";

export type CheckMechanicalHomeState =
    | "initial"
    | "prepared"
    | "homing"
    | "homed"
    | "errored"
    | "confirmed"
    | "skipped";
export type CheckMechanicalHome = {
    state: CheckMechanicalHomeState;
    result: Result<void> | null;
};

export type Store = CheckMechanicalHome & {
    busy: boolean;
    prepare: () => Promise<void>;
    home: () => Promise<void>;
    confirm: () => Promise<void>;
    skip: () => Promise<void>;
    cancel: () => Promise<void>;
};

export const store = create<Store>(({ set }) => {
    const activity = createActivityStore<CheckMechanicalHome>("check_mechanical_home");
    const { run } = activity.get();

    activity.subscribe(({ state, meta: { running_action } }) => {
        set({ ...state, busy: !!running_action });
    });

    return {
        state: "initial",
        result: null,
        busy: false,
        prepare: async () => {
            return await run("prepare");
        },
        home: async () => {
            return await run("home");
        },
        confirm: async () => {
            return await run("confirm");
        },
        skip: async () => {
            return await run("skip");
        },
        cancel: async () => {
            return await run("cancel");
        },
    };
});
