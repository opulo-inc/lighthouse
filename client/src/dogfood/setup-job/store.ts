/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import { createActivityStore } from "@glimmer/dogfood/stores/framework";
import type { Job } from "../job/schema";

export type SetupJob = Job;

const activityStore = createActivityStore<SetupJob>("setup_job");

export const store = create<SetupJob>(({ get, set }) => {
    activityStore.subscribe(({ state }) => {
        set({ ...state });
    });

    return {
        parts: [],
        feeders: [],
        boards: [],
    };
});

export async function setBoardEnabled(board_name: string, enabled: boolean) {
    return await activityStore.get().run("set_board_enabled", { board_name, enabled });
}

export async function setFiducialEnabled(boardName: string, fiducialName: string, enabled: boolean) {
    return await activityStore
        .get()
        .run("set_fiducial_enabled", { board_name: boardName, fiducial_name: fiducialName, enabled });
}

export async function setPlacementEnabled(boardName: string, placementName: string, enabled: boolean) {
    return await activityStore
        .get()
        .run("set_placement_enabled", { board_name: boardName, placement_name: placementName, enabled });
}

export async function setFeederEnabled(feederName: string, enabled: boolean) {
    return await activityStore.get().run("set_feeder_enabled", { feeder_name: feederName, enabled });
}

export async function startPreflight() {
    return await activityStore.get().run("start_preflight");
}

export async function startFlight() {
    return await activityStore.get().run("start_flight");
}
