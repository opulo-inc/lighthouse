/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec3 } from "@glimmer/dogfood/common/geometry";
import { createHostStore } from "@glimmer/dogfood/stores";

import type { Check, FeederCheck } from "./schema";

const { store, call } = createHostStore<Check>("preflight.feeders", {
    state: "initial",
    current_feeder: null,
    feeders: [],
    is_optional: false,
    is_all_feeders_done: false,
    is_ready_for_flight: false,
    is_done: false,
    outcome: "not_done",
});

export { store };

export const actions = {
    async start() {
        return await call("start");
    },
    async startChecking() {
        return await call("start_checking");
    },
    async confirm() {
        return await call("confirm");
    },
    async skip() {
        return await call("skip");
    },
};

const { store: feederStore, call: feederCall } = createHostStore<FeederCheck>("preflight.feeder", {
    state: "initial",
    name: "",
    part: "",
    nozzle: "",
    pick_position: null,
    feed_distance_mm: 0,
    rotation_in_tape: 0,
    photon_address: null,
    is_present: false,
    is_confirmed: false,
    is_optional: false,
    is_done: false,
    outcome: "not_done",
});

export { feederStore };

export const feederActions = {
    async start() {
        return await feederCall("start");
    },
    async checkPresence() {
        return await feederCall("check_presence");
    },
    async checkPickPosition() {
        return await feederCall("check_pick_position");
    },
    async adjustPickPosition(position: Vec3) {
        return await feederCall("adjust_pick_position", { position });
    },
    async confirmPickPosition() {
        return await feederCall("confirm_pick_position");
    },
    async skip() {
        return await feederCall("skip");
    },
};
