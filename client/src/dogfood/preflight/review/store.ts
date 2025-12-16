/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import { createActivityStore } from "../../stores/framework";
import type { ItemView, Review, ViewableItemKey } from "./schema";

export type Store = Review & {
    busy: boolean;
};

const activityStore = createActivityStore<Review>("review");

export const store = create<Store>(({ set }) => {
    activityStore.subscribe(({ state, meta: { running_action } }) => {
        set({
            ...state,
            busy: !!running_action,
        });
    });

    return {
        job: {
            feeders: [],
            parts: [],
            boards: [],
            placement: [],
        },
        state: "initial",
        current_item_key: null,
        current_item: null,
        current_view: null,
        calibration_info: {
            visual_home_position: [0, 0],
            bottom_camera_position: [0, 0, 0],
            bottom_camera_pixels_per_mm: 0,
            primary_nozzle_offset: [0, 0, 0],
            secondary_nozzle_offset: [0, 0, 0],
            workplane_z: 0,
        },
        was_started: false,
        was_completed: false,
        was_skipped: false,
        was_cancelled: false,
        is_done: false,
        busy: false,
    };
});

export const actions = {
    async confirm(): Promise<void> {
        return await activityStore.get().run("confirm");
    },
    async cancel(): Promise<void> {
        return await activityStore.get().run("cancel");
    },
    async moveToPark(): Promise<void> {
        return await activityStore.get().run("move_to_park");
    },
    async viewItem(item: ViewableItemKey, view: ItemView): Promise<void> {
        return await activityStore.get().run("view_item", { item, view });
    },
};
