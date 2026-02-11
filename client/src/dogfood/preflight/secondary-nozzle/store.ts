/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import { create } from "@glimmer/dogfood/stores/remote";

import type { NozzleOptions } from "../common/measurement";
import type { Check } from "./schema";

const { store, mutate, isBusy } = create<Check>("preflight.secondary_nozzle", {
    state: "initial",
    name: "",
    reference_position: [0, 0, 0],
    initial_position: [0, 0, 0],
    initial_offset: [0, 0, 0],
    position: [0, 0, 0],
    offset: [0, 0, 0],
    options: {
        light_sensitivity: 0,
        diameter: 0,
    },
    result: null,
    was_manual: false,
    is_done: false,
    outcome: "not_done",
});

export { isBusy, store };

export const actions = {
    async start() {
        return await mutate("start");
    },

    async moveToReference() {
        return await mutate("move_to_reference");
    },

    async measure() {
        return await mutate("measure");
    },

    async adjustOptions(options: NozzleOptions) {
        return await mutate("adjust_options", { options });
    },

    async adjustPosition(position: Vec2) {
        return await mutate("adjust_position", { position });
    },

    async confirmMeasured() {
        return await mutate("confirm_measured");
    },

    async confirmManual() {
        return await mutate("confirm_manual");
    },

    async skip() {
        return await mutate("skip");
    },
};
