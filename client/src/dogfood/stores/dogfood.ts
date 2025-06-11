/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";
import { connectionCall, onConnect } from "@glimmer/stores/connection";

export type UIState = {
    config: Config;
    current_activity: "empty" | "default" | "preflight" | "flight";
    preflight_prompt: PreflightPrompt | null;
    flight_progress: FlightProgressReport | null;
};

export type PreflightPrompt = {
    message: string;
    options: string[];
    context: Record<string, string>;
};

export type FlightProgressReport = {
    message: string;
    context: Record<string, string>;
};

export type Config = {
    job: JobConfig;
    feeders: FeedersConfig;
};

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

export type DogfoodState = UIState;

export type DogfoodActions = {
    initialize: () => void;
    getUIState: () => Promise<UIState>;
    setBoardEnabled: (board_name: string, enabled: boolean) => Promise<void>;
    setPlacementEnabled: (board_name: string, placement_name: string, enabled: boolean) => Promise<void>;
    setFeederEnabled: (feeder_name: string, enabled: boolean) => Promise<void>;
    setFeederPart: (feeder_name: string, part_name: string) => Promise<void>;
    setFeederPickXYZ: (feeder_name: string, pick_xyz: [number, number, number]) => Promise<void>;
    startPreflight: () => Promise<void>;
    preflightCancel: () => Promise<void>;
};

export const dogfoodStore = create<DogfoodState & DogfoodActions>(({ get, set }) => {
    return {
        config: {
            job: {
                boards: {},
                parts: {},
                use_visual_home: true,
                use_visual_nozzle_calibration: true,
            },
            feeders: {
                feeders: {},
            },
        },
        current_activity: "empty",
        preflight_prompt: null,
        flight_progress: null,
        initialize: () => {
            onConnect(async () => {
                await get().getUIState();
            });
            // TODO: UI state should be an event, since it can change outside of our control.
        },
        getUIState: async () => {
            const response = await connectionCall<UIState>("dogfood.get_ui_state");
            set(response);
            return response;
        },
        /* Default activity */
        setBoardEnabled: async (board_name: string, enabled: boolean) => {
            await connectionCall("dogfood.default.set_board_enabled", {
                board_name,
                enabled,
            });
            await get().getUIState();
        },
        setPlacementEnabled: async (board_name: string, placement_reference: string, enabled: boolean) => {
            await connectionCall("dogfood.default.set_placement_enabled", {
                board_name,
                placement_reference,
                enabled,
            });
            await get().getUIState();
        },
        setFeederEnabled: async (feeder_name: string, enabled: boolean) => {
            await connectionCall("dogfood.default.set_feeder_enabled", {
                feeder_name,
                enabled,
            });
            await get().getUIState();
        },
        setFeederPart: async (feeder_name: string, part_name: string) => {
            await connectionCall("dogfood.default.set_feeder_part", {
                feeder_name,
                part_name,
            });
            await get().getUIState();
        },
        setFeederPickXYZ: async (feeder_name: string, pick_xyz: [number, number, number]) => {
            await connectionCall("dogfood.default.set_feeder_pick_xyz", {
                feeder_name,
                pick_xyz,
            });
            await get().getUIState();
        },
        startPreflight: async () => {
            await connectionCall("dogfood.default.start_preflight", {});
            await get().getUIState();
        },
        /* Preflight activity */
        preflightCancel: async () => {
            await connectionCall("dogfood.preflight.cancel", {});
            await get().getUIState();
        },
    };
});
