/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec3 } from "@glimmer/dogfood/common/geometry";
import { create } from "@glimmer/rpc/controller";

import type { Check, FeederCheck } from "./schema";

const { store, mutate, isBusy } = create<Check>("preflight.feeders", {
    state: "initial",
    current_feeder: null,
    feeders: [],
    is_optional: false,
    is_all_feeders_done: false,
    is_ready_for_flight: false,
    is_done: false,
    outcome: "not_done",
});

export { isBusy, store };

export const actions = {
    async start() {
        return await mutate("start");
    },
    async startChecking() {
        return await mutate("start_checking");
    },
    async confirm() {
        return await mutate("confirm");
    },
    async skip() {
        return await mutate("skip");
    },
};

const {
    store: feederStore,
    mutate: mutateFeeder,
    isBusy: isFeederBusy,
} = create<FeederCheck>("preflight.feeder", {
    state: "initial",
    name: "",
    part: "",
    nozzle: "",
    pick_position: null,
    rotation: 0,
    feed_distance_mm: 0,
    rotation_in_tape: 0,
    photon_address: null,
    is_present: false,
    is_confirmed: false,
    is_optional: false,
    is_done: false,
    outcome: "not_done",
});

export { feederStore, isFeederBusy };

export const feederActions = {
    async start() {
        return await mutateFeeder("start");
    },
    async checkPresence() {
        return await mutateFeeder("check_presence");
    },
    async checkPickPosition() {
        return await mutateFeeder("check_pick_position");
    },
    async adjustPickPosition(position: Vec3) {
        return await mutateFeeder("adjust_pick_position", { position });
    },
    async confirmPickPosition() {
        return await mutateFeeder("confirm_pick_position");
    },
    async skip() {
        return await mutateFeeder("skip");
    },
};
