/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import { create } from "@glimmer/dogfood/stores/remote";

import type { FiducialOptions } from "../common/measurement";

import { type BoardCheck, type Check, type FiducialCheck } from "./schema";

const { store, mutate, isBusy } = create<Check>("preflight.boards", {
    state: "initial",
    current_board: null,
    boards: [],
    is_optional: false,
    is_all_boards_done: false,
    is_done: false,
    outcome: "not_done",
});

export { isBusy, store };

export const actions = {
    async start() {
        return await mutate("start");
    },
    async startChecking() {
        return await mutate("startChecking");
    },
    async confirm() {
        return await mutate("confirm");
    },
    async skip() {
        return await mutate("skip");
    },
};

const {
    store: boardStore,
    mutate: mutateBoard,
    isBusy: isBoardBusy,
} = create<BoardCheck>("preflight.board", {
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

export { boardStore, isBoardBusy };

export const boardActions = {
    async start() {
        return await mutateBoard("start");
    },
    async startChecking() {
        return await mutateBoard("startChecking");
    },
    async confirm() {
        return await mutateBoard("confirm");
    },
    async skip() {
        return await mutateBoard("skip");
    },
};

const {
    store: fiducialStore,
    mutate: mutateFiducial,
    isBusy: isFiducialBusy,
} = create<FiducialCheck>("preflight.fiducial", {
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

export { fiducialStore, isFiducialBusy };

export const fiducialActions = {
    async start() {
        return await mutateFiducial("start");
    },
    async moveToStart() {
        return await mutateFiducial("move_to_start");
    },
    async measure() {
        return await mutateFiducial("measure");
    },
    async adjustPosition(position: Vec2) {
        return await mutateFiducial("adjust_position", { position });
    },
    async adjustOptions(options: FiducialOptions) {
        return await mutateFiducial("adjust_options", { options });
    },
    async confirmMeasured() {
        return await mutateFiducial("confirm_measured");
    },
    async confirmManual() {
        return await mutateFiducial("confirm_manual");
    },
    async skip() {
        return await mutateFiducial("skip");
    },
};
