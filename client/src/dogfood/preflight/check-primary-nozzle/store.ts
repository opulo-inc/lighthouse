/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import { createActivityStore } from "../../stores/framework";

import type { Vec3 } from "@glimmer/dogfood/common/geometry";
import type { CheckPrimaryNozzle } from "./schema";

export type Store = CheckPrimaryNozzle & {
    busy: boolean;
};

const activityStore = createActivityStore<CheckPrimaryNozzle>("check_primary_nozzle");

export const store = create<Store>(({ set }) => {
    activityStore.subscribe(({ state, meta: { running_action } }) => {
        set({
            ...state,
            busy: !!running_action,
        });
    });

    return {
        state: "initial",
        name: "",
        reference_position: [0, 0, 0],
        initial_offset: [0, 0, 0],
        initial_position: [0, 0, 0],
        position: [0, 0, 0],
        offset: [0, 0, 0],
        was_started: false,
        was_completed: false,
        was_skipped: false,
        was_cancelled: false,
        is_done: false,
        busy: false,
    };
});

export const actions = {
    async prepare(): Promise<void> {
        return await activityStore.get().run("prepare");
    },
    async moveToReference(): Promise<void> {
        return await activityStore.get().run("move_to_reference");
    },
    async adjustPosition(position: Vec3): Promise<void> {
        return await activityStore.get().run("adjust_position", { position });
    },
    async confirm(): Promise<void> {
        return await activityStore.get().run("confirm");
    },
    async skip(): Promise<void> {
        return await activityStore.get().run("skip");
    },
    async cancel(): Promise<void> {
        return await activityStore.get().run("cancel");
    },
};
