/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2, Vec3 } from "@glimmer/dogfood/common/geometry";
import { create } from "@glimmer/dogfood/stores/remote";

import type { NozzleOptions } from "../common/measurement";
import type { Check } from "./schema";

const { store, mutate, isBusy } = create<Check>("preflight.bottom_camera", {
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
    is_done: false,
    outcome: "not_done",
});

export { isBusy, store };

export const actions = {
    async start() {
        return await mutate("start");
    },
    async moveToInitial() {
        return await mutate("move_to_initial");
    },
    async measurePosition() {
        return await mutate("measure_position");
    },
    async adjustPosition(position: Vec2 | Vec3) {
        if (position.length == 2) {
            position = [...position, store.get().position[2]];
        }
        return await mutate("adjust_position", { position });
    },
    async adjustOptions(options: NozzleOptions) {
        return await mutate("adjust_options", { options });
    },
    async confirmMeasuredPosition() {
        return await mutate("confirm_measured_position");
    },
    async confirmManualPosition() {
        return await mutate("confirm_manual_position");
    },
    async measurePixelsPerMM() {
        return await mutate("measure_pixels_per_mm");
    },
    async confirmMeasuredPixelsPerMM() {
        return await mutate("confirm_measured_pixels_per_mm");
    },
    async confirmManualPixelsPerMM() {
        return await mutate("confirm_manual_pixels_per_mm");
    },
    async skip() {
        return await mutate("skip");
    },
};
