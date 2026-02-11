/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec3 } from "@glimmer/dogfood/common/geometry";
import { create } from "@glimmer/dogfood/stores/remote";
import type { Check } from "./schema";

const { store, mutate, isBusy } = create<Check>("preflight.primary_nozzle", {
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

export { isBusy, store };

export const actions = {
    async start() {
        return await mutate("start");
    },
    async moveToReference() {
        return await mutate("move_to_reference");
    },
    async adjustPosition(position: Vec3) {
        return await mutate("adjust_position", { position });
    },
    async confirm() {
        return await mutate("confirm");
    },
    async skip() {
        return await mutate("skip");
    },
};
