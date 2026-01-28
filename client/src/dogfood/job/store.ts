/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { createHostStore } from "@glimmer/dogfood/stores";

import { type Job } from "./schema";

const { store, call } = createHostStore<Job>("job", {
    parts: [],
    feeders: [],
    boards: [],
});

export { store };

export const actions = {
    async get() {
        return await call<Job>("get");
    },

    async setBoardEnabled(board_name: string, enabled: boolean) {
        return await call("set_board_enabled", { board_name, enabled });
    },

    async setFiducialEnabled(boardName: string, fiducialName: string, enabled: boolean) {
        return await call("set_fiducial_enabled", {
            board_name: boardName,
            fiducial_name: fiducialName,
            enabled,
        });
    },

    async setPlacementEnabled(boardName: string, placementName: string, enabled: boolean) {
        return await call("set_placement_enabled", {
            board_name: boardName,
            placement_name: placementName,
            enabled,
        });
    },

    async setFeederEnabled(feederName: string, enabled: boolean) {
        return await call("set_feeder_enabled", { feeder_name: feederName, enabled });
    },
};
