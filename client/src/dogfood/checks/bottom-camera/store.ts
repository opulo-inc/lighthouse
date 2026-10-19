/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create as _create } from "@glimmer/rpc/controller";

import type { Check, NozzleOptions, Vec2, Vec3 } from "./schema";

export default function create(name: string) {
    const { store, mutate, isBusy } = _create<Check>(name, {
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

    return {
        store,
        isBusy,
        actions: {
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
        },
    };
}

export type Store = ReturnType<typeof create>;
