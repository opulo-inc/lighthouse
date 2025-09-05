/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import { createActivityStore } from "@glimmer/dogfood/stores/framework";
import type { FeedersConfig, JobConfig } from "./types";

export type Store = {
    job_config: JobConfig | null;
    feeders_config: FeedersConfig | null;
    setBoardEnabled: (board_name: string, enabled: boolean) => Promise<void>;
    setFiducialEnabled: (board_name: string, fiducial_name: string, enabled: boolean) => Promise<void>;
    setPlacementEnabled: (board_name: string, placement_reference: string, enabled: boolean) => Promise<void>;
    setFeederEnabled: (feeeder_name: string, enabled: boolean) => Promise<void>;
    startPreflight: () => Promise<void>;
};

export const store = create<Store>(({ get, set }) => {
    const activity = createActivityStore<Store>("configure_job");
    const { run } = activity.get();

    activity.subscribe(({ state }) => {
        set({ ...state });
    });

    return {
        job_config: null,
        feeders_config: null,
        setBoardEnabled: async (board_name: string, enabled: boolean) =>
            await run("set_board_enabled", { board_name, enabled }),
        setFiducialEnabled: async (board_name, fiducial_name, enabled) =>
            await run("set_fiducial_enabled", { board_name, fiducial_name, enabled }),
        setPlacementEnabled: async (board_name, placement_reference, enabled) =>
            await run("set_fiducial_enabled", { board_name, placement_reference, enabled }),
        setFeederEnabled: async (feeder_name, enabled) => await run("set_feeder_enabled", { feeder_name, enabled }),
        startPreflight: async () => await run("start_preflight"),
    };
});
