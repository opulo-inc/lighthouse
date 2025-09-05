/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import { emptyBoardPose, type BoardPose } from "@glimmer/dogfood/common/pnp";
import { createActivityStore } from "../../stores/framework";
import type { Fiducial } from "../common/measure-fiducial-workflow";

export type Board = {
    name: string;
    fiducials: Record<string, Fiducial>;
    rough_pose: BoardPose;
    measured_pose: BoardPose | null;
};

export const emptyBoard = (): Board => ({
    name: "",
    fiducials: {},
    rough_pose: emptyBoardPose(),
    measured_pose: null,
});

export type CheckBoardState = "initial" | "checking" | "pending" | "skipped" | "confirmed";
export type CheckBoard = {
    state: CheckBoardState;
    initial: Board;
    pending: Board | null;
};

export type Store = CheckBoard & {
    busy: boolean;
    start: () => Promise<void>;
    confirm: () => Promise<void>;
    skip: () => Promise<void>;
    cancel: () => Promise<void>;
};

export const store = create<Store>(({ set }) => {
    const activity = createActivityStore<CheckBoard>("check_board");
    const { run } = activity.get();

    activity.subscribe(({ state, running_action }) => {
        set({
            ...state,
            busy: !!running_action,
        });
    });

    return {
        state: "initial",
        initial: emptyBoard(),
        pending: null,

        busy: false,

        start: async () => await run("start"),
        confirm: async () => await run("confirm"),
        skip: async () => await run("skip"),
        cancel: async () => await run("cancel"),
    };
});
