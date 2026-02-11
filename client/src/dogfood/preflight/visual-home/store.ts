/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import { create } from "@glimmer/dogfood/stores/remote";

import type { FiducialOptions } from "../common/measurement";
import type { Check } from "./schema";

const { store, isBusy, mutate, query } = create<Check>("preflight.visual_home", {
    state: "initial",
    position: null,
    initial_position: null,
    measured_position: null,
    options: {
        light_sensitivity: 0,
        diameter: 0,
        margin: 0,
    },
    result: null,
    is_optional: false,
    was_manual: false,
    is_done: false,
    outcome: "not_done",
});

export { isBusy, store };

export const actions = {
    async get() {
        return await query<Check>("get");
    },
    async start() {
        return await mutate("start");
    },
    async moveToInitial() {
        return await mutate("move_to_initial");
    },
    async measure() {
        return await mutate("measure");
    },
    async adjustOptions(options: FiducialOptions) {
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
