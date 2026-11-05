/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/rpc/controller";

import { type Board, type Fiducial, type Job, type Part, type Placement } from "./schema";
export { type Board, type Fiducial, type Job, type Part, type Placement };

const { store, query, mutate } = create<Job>("job", {
    parts: [],
    boards: [],
});

export { store };

export const actions = {
    async get() {
        return await query<Job>("get");
    },

    async save() {
        return await mutate<Job>("save");
    },

    async setBoardEnabled(board_name: string, enabled: boolean) {
        return await mutate("set_board_enabled", { board_name, enabled });
    },

    async setFiducialEnabled(boardName: string, fiducialName: string, enabled: boolean) {
        return await mutate("set_fiducial_enabled", {
            board_name: boardName,
            fiducial_name: fiducialName,
            enabled,
        });
    },

    async setPlacementEnabled(boardName: string, placementName: string, enabled: boolean) {
        return await mutate("set_placement_enabled", {
            board_name: boardName,
            placement_name: placementName,
            enabled,
        });
    },
};
