/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import { createActivityStore } from "../../stores/framework";
import type { MeasureNozzleOptions } from "../common/measure-nozzle-options";
import type { CheckSecondaryNozzle } from "./schema";

export type Store = CheckSecondaryNozzle & {
    busy: boolean;
};

const activityStore = createActivityStore<CheckSecondaryNozzle>("check_secondary_nozzle");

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
        initial_position: [0, 0, 0],
        initial_offset: [0, 0],
        position: [0, 0],
        offset: [0, 0],
        options: {
            light_sensitivity: 0,
            diameter: 0,
        },
        result: null,
        was_manual: false,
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

    async moveToStart(): Promise<void> {
        return await activityStore.get().run("move_to_start");
    },

    async measure(): Promise<void> {
        return await activityStore.get().run("measure");
    },

    async adjustOptions(options: MeasureNozzleOptions): Promise<void> {
        return await activityStore.get().run("adjust_options", { options });
    },

    async adjustPosition(position: Vec2): Promise<void> {
        return await activityStore.get().run("adjust_position", { position });
    },

    async confirmMeasured(): Promise<void> {
        return await activityStore.get().run("confirm_measured");
    },

    async confirmManual(): Promise<void> {
        return await activityStore.get().run("confirm_manual");
    },

    async skip(): Promise<void> {
        return await activityStore.get().run("skip");
    },

    async cancel(): Promise<void> {
        return await activityStore.get().run("cancel");
    },
};
