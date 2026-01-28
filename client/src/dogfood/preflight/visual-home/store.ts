/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import { createHostStore } from "@glimmer/dogfood/stores";

import type { FiducialOptions } from "../common/measurement";
import type { Check } from "./schema";

const { store, promises, call } = createHostStore<Check>("preflight.visual_home", {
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

export { promises, store };

export const actions = {
    async get() {
        return await call<Check>("get");
    },
    async start() {
        return await call("start");
    },
    async moveToInitial() {
        return await call("move_to_initial");
    },
    async measure() {
        return await call("measure");
    },
    async adjustOptions(options: FiducialOptions) {
        return await call("adjust_options", { options });
    },
    async adjustPosition(position: Vec2) {
        return await call("adjust_position", { position });
    },
    async confirmMeasured() {
        return await call("confirm_measured");
    },
    async confirmManual() {
        return await call("confirm_manual");
    },
    async skip() {
        return await call("skip");
    },
};
