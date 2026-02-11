/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/dogfood/stores/remote";

import type { Check, ViewableItemKey } from "./schema";

const { store, mutate, isBusy } = create<Check>("preflight.review", {
    job: {
        feeders: [],
        parts: [],
        boards: [],
    },
    state: "initial",
    current_key: null,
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
    is_done: false,
    outcome: "not_done",
});

export { isBusy, store };

export const actions = {
    async start() {
        return await mutate("start");
    },
    async moveToPark() {
        return await mutate("move_to_park");
    },
    async viewItem(key: ViewableItemKey) {
        return await mutate("view_item", { key });
    },
    async confirm() {
        return await mutate("confirm");
    },
};
