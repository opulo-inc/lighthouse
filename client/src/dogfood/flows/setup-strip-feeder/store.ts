/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/rpc/controller";

import type { Vec2 } from "@glimmer/schema/glimmer.common.geometry.vec2";
import type { Vec3 } from "@glimmer/schema/glimmer.common.geometry.vec3";
import type { Flow } from "./schema";

const { store, mutate, isBusy } = create<Flow>("flows.setup_strip_feeder", {
    state: "initial",
    feeder_name: "",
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
    async moveXy(position: Vec2) {
        return await mutate("move_xy", { position });
    },
    async confirmXy() {
        return await mutate("confirm_xy");
    },
    async moveXyz(position: Vec3) {
        return await mutate("move_xyz", { position });
    },
    async confirmXyz() {
        return await mutate("confirm_xyz");
    },
    async confirmConfig() {
        return await mutate("confirm_config");
    },
    async confirm() {
        return await mutate("confirm");
    },
    async cancel() {
        return await mutate("cancel");
    },
};
