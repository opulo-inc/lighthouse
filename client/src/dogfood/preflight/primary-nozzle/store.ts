/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec3 } from "@glimmer/dogfood/common/geometry";
import { createHostStore } from "@glimmer/dogfood/stores";
import type { Check } from "./schema";

const { store, call } = createHostStore<Check>("preflight.primary_nozzle", {
    state: "initial",
    name: "",
    reference_position: [0, 0, 0],
    initial_offset: [0, 0, 0],
    initial_position: [0, 0, 0],
    position: [0, 0, 0],
    offset: [0, 0, 0],
    is_done: false,
    outcome: "not_done",
});

export { store };

export const actions = {
    async start() {
        return await call("start");
    },
    async moveToReference() {
        return await call("move_to_reference");
    },
    async adjustPosition(position: Vec3) {
        return await call("adjust_position", { position });
    },
    async confirm() {
        return await call("confirm");
    },
    async skip() {
        return await call("skip");
    },
};
