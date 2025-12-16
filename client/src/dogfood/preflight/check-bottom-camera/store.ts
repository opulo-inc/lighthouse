/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import type { Vec2, Vec3 } from "@glimmer/dogfood/common/geometry";
import { createActivityStore } from "../../stores/framework";
import type { MeasureNozzleOptions } from "../common/measure-nozzle-options";
import type { CheckBottomCamera } from "./schema";

export type Store = CheckBottomCamera & {
    busy: boolean;
};

const activityStore = createActivityStore<CheckBottomCamera>("check_bottom_camera");

export const store = create<Store>(({ set }) => {
    activityStore.subscribe(({ state, meta: { running_action } }) => {
        set({
            ...state,
            busy: !!running_action,
        });
    });

    return {
        state: "initial",
        initial_position: [0, 0, 0],
        initial_pixels_per_mm: 0,
        position: [0, 0, 0],
        pixels_per_mm: 0,
        options: {
            light_sensitivity: 0,
            diameter: 0,
        },
        position_result: null,
        pixels_per_mm_result: null,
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
    async measurePosition(): Promise<void> {
        return await activityStore.get().run("measure_position");
    },
    async adjustPosition(position: Vec2 | Vec3): Promise<void> {
        if (position.length == 2) {
            position = [...position, store.get().position[2]];
        }
        return await activityStore.get().run("adjust_position", { position });
    },
    async adjustOptions(options: MeasureNozzleOptions): Promise<void> {
        return await activityStore.get().run("adjust_options", { options });
    },
    async confirmMeasuredPosition(): Promise<void> {
        return await activityStore.get().run("confirm_measured_position");
    },
    async confirmManualPosition(): Promise<void> {
        return await activityStore.get().run("confirm_manual_position");
    },
    async measurePixelsPerMM(): Promise<void> {
        return await activityStore.get().run("measure_pixels_per_mm");
    },
    async confirmMeasuredPixelsPerMM(): Promise<void> {
        return await activityStore.get().run("confirm_measured_pixels_per_mm");
    },
    async confirmManualPixelsPerMM(): Promise<void> {
        return await activityStore.get().run("confirm_manual_pixels_per_mm");
    },
    async skip(): Promise<void> {
        return await activityStore.get().run("skip");
    },
    async cancel(): Promise<void> {
        return await activityStore.get().run("cancel");
    },
};
