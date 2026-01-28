/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import { createHostStore } from "@glimmer/dogfood/stores";

import type { FiducialOptions } from "../common/measurement";

import { type BoardCheck, type Check, type FiducialCheck } from "./schema";

const { store, call } = createHostStore<Check>("preflight.boards", {
    state: "initial",
    current_board: null,
    boards: [],
    is_optional: false,
    is_all_boards_done: false,
    is_done: false,
    outcome: "not_done",
});

export { store };

export const actions = {
    async start() {
        return await call("start");
    },
    async startChecking() {
        return await call("startChecking");
    },
    async confirm() {
        return await call("confirm");
    },
    async skip() {
        return await call("skip");
    },
};

const { store: boardStore, call: boardCall } = createHostStore<BoardCheck>("preflight.board", {
    name: "",
    position: [0, 0],
    rotation: 0,
    state: "initial",
    current_fiducial: null,
    fiducials: [],
    is_optional: false,
    is_all_fiducials_done: false,
    is_ready_for_flight: false,
    has_calculated_pose: false,
    is_done: false,
    outcome: "not_done",
});

export { boardStore };

export const boardActions = {
    async start() {
        return await boardCall("start");
    },
    async startChecking() {
        return await boardCall("startChecking");
    },
    async confirm() {
        return await boardCall("confirm");
    },
    async skip() {
        return await boardCall("skip");
    },
};

const {
    store: fiducialStore,
    call: fiducialCall,
    promises: fiducialPromises,
} = createHostStore<FiducialCheck>("preflight.fiducial", {
    name: "",
    board_name: "",
    board_position: [0, 0],
    state: "initial",
    initial_position: null,
    position: null,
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

export { fiducialPromises, fiducialStore };

export const fiducialActions = {
    async start() {
        return await fiducialCall("start");
    },
    async moveToStart() {
        return await fiducialCall("move_to_start");
    },
    async measure() {
        return await fiducialCall("measure");
    },
    async adjustPosition(position: Vec2) {
        return await fiducialCall("adjust_position", { position });
    },
    async adjustOptions(options: FiducialOptions) {
        return await fiducialCall("adjust_options", { options });
    },
    async confirmMeasured() {
        return await fiducialCall("confirm_measured");
    },
    async confirmManual() {
        return await fiducialCall("confirm_manual");
    },
    async skip() {
        return await fiducialCall("skip");
    },
};
