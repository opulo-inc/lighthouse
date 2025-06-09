/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";
import { connectionCall, onConnect } from "@glimmer/stores/connection";

export type JobConfig = {
    boards: Record<string, BoardConfig>;
    parts: Record<string, PartConfig>;
    use_visual_home: boolean;
    use_visual_nozzle_calibration: boolean;
};

export type BoardConfig = {
    name: string;
    is_enabled: boolean;
    placements: Record<string, PlacementConfig>;
    rough_position: [number, number];
    rough_rotation: number; // TODO: Is this correct?

    use_visual_positioning: boolean;
};

export type PlacementConfig = {
    reference: string;
    value: string;
    package: string | null;
    position: [number, number];
    rotation: number;
    part: string | null;
    is_enabled: boolean;
    is_fiducial: boolean;
};

export type PartConfig = {
    name: string;
    size: [number, number] | number;
    thickness: number;
    light_sensitivity: number;
    use_visual_align: boolean;
    nozzle: "left" | "right";
};

export type FeedersConfig = {
    feeders: Record<string, FeederConfig>;
};

export type FeederConfig = {
    name: string;
    photon_address: number;
    is_enabled: boolean;
    part_name: string | null;
    pick_xyz: [number, number, number] | null;
    feed_distance_mm: number;
};

export type DogfoodState = {
    jobConfig: JobConfig;
    feedersConfig: FeedersConfig;
};

export type DogfoodActions = {
    initialize: () => void;
    getJobConfig: () => Promise<JobConfig>;
    setJobBoardEnabled: (board_name: string, enabled: boolean) => Promise<void>;
    setJobBoardPlacementEnabled: (board_name: string, placement_name: string, enabled: boolean) => Promise<void>;
    getFeedersConfig: () => Promise<FeedersConfig>;
    setFeedersConfigFeederEnabled: (feeder_name: string, enabled: boolean) => Promise<void>;
    setFeedersConfigFeederPart: (feeder_name: string, part_name: string) => Promise<void>;
    setFeedersConfigFeederPickXYZ: (feeder_name: string, pick_xyz: [number, number, number]) => Promise<void>;
};

export const dogfoodStore = create<DogfoodState & DogfoodActions>(({ get, set }) => {
    return {
        jobConfig: {
            boards: {},
            parts: {},
            use_visual_home: true,
            use_visual_nozzle_calibration: true,
        },
        feedersConfig: {
            feeders: {},
        },
        initialize: () => {
            onConnect(async () => {
                await get().getJobConfig();
                await get().getFeedersConfig();
            });
        },
        getJobConfig: async () => {
            const response = await connectionCall<JobConfig>("dogfood.get_job_config");
            set({ jobConfig: response });
            return response;
        },
        setJobBoardEnabled: async (board_name: string, enabled: boolean) => {
            await connectionCall("dogfood.set_job_board_enabled", {
                board_name,
                enabled,
            });
            await get().getJobConfig();
        },
        setJobBoardPlacementEnabled: async (board_name: string, placement_reference: string, enabled: boolean) => {
            await connectionCall("dogfood.set_job_board_placement_enabled", {
                board_name,
                placement_reference,
                enabled,
            });
            await get().getJobConfig();
        },
        getFeedersConfig: async () => {
            const response = await connectionCall<FeedersConfig>("dogfood.get_feeders_config");
            set({ feedersConfig: response });
            return response;
        },
        setFeedersConfigFeederEnabled: async (feeder_name: string, enabled: boolean) => {
            await connectionCall("dogfood.set_feeders_config_feeder_enabled", {
                feeder_name,
                enabled,
            });
            await get().getFeedersConfig();
        },
        setFeedersConfigFeederPart: async (feeder_name: string, part_name: string) => {
            await connectionCall("dogfood.set_feeders_config_feeder_part", {
                feeder_name,
                part_name,
            });
            await get().getFeedersConfig();
        },
        setFeedersConfigFeederPickXYZ: async (feeder_name: string, pick_xyz: [number, number, number]) => {
            await connectionCall("dogfood.set_feeders_config_feeder_pick_xyz", {
                feeder_name,
                pick_xyz,
            });
            await get().getFeedersConfig();
        },
    };
});
