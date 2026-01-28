/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2, Vec3 } from "@glimmer/dogfood/common/geometry";
import { createHostStore } from "@glimmer/dogfood/stores";

import type { MeasureNozzleOptions } from "../common/measure-nozzle-options";
import type { Check } from "./schema";

const { store, call } = createHostStore<Check>("preflight.bottom_camera", {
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

export { store };

export const actions = {
    async start() {
        return await call("bottom_camera.start");
    },
    async moveToInitial() {
        return await call("bottom_camera.move_to_initial");
    },
    async measurePosition() {
        return await call("bottom_camera.measure_position");
    },
    async adjustPosition(position: Vec2 | Vec3) {
        if (position.length == 2) {
            position = [...position, store.get().position[2]];
        }
        return await call("bottom_camera.adjust_position", { position });
    },
    async adjustOptions(options: MeasureNozzleOptions) {
        return await call("bottom_camera.adjust_options", { options });
    },
    async confirmMeasuredPosition() {
        return await call("bottom_camera.confirm_measured_position");
    },
    async confirmManualPosition() {
        return await call("bottom_camera.confirm_manual_position");
    },
    async measurePixelsPerMM() {
        return await call("bottom_camera.measure_pixels_per_mm");
    },
    async confirmMeasuredPixelsPerMM() {
        return await call("bottom_camera.confirm_measured_pixels_per_mm");
    },
    async confirmManualPixelsPerMM() {
        return await call("bottom_camera.confirm_manual_pixels_per_mm");
    },
    async skip() {
        return await call("bottom_camera.skip");
    },
};
