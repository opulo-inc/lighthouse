/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/rpc/controller";

import type { Vec3 } from "@glimmer/schema/glimmer.common.geometry.vec3";
import type { Flow } from "./schema";

const { store, mutate, isBusy } = create<Flow>("flows.setup_photon_feeder", {
    state: "initial",
    feeder_name: "",
    outcome: "not_done",
});

export { isBusy, store };

export const actions = {
    async start() {
        return await mutate("start");
    },
    async checkPresence() {
        return await mutate("check_presence");
    },
    async updateAddress(address: number) {
        return await mutate("update_address", { address });
    },
    async confirmAddress() {
        return await mutate("confirm_address");
    },
    async move(position: Vec3) {
        return await mutate("move", { position });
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
