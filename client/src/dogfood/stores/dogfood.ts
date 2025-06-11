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
    flight_progress: FlightProgressReport | null;
    preflight: PreflightUIState;
};

export type PreflightUIState = {
    mechanical_home_checked: boolean;
    visual_home_checked: boolean;
    nozzle_offsets_checked: boolean;
    feeders_checked: boolean;
    boards_checked: boolean;
    complete: boolean;
    prompt: PreflightPrompt | null;
};

export type PreflightPrompt = {
    message: string;
    options: string[];
    context: PreflightPromptContext;
};

type PreflightPromptContext = Record<string, string>;

export type FlightProgressReport = {
    message: string;
    context: FlightProgressReportContext;
};

type FlightProgressReportContext = Record<string, string>;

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
    preflightAnswerPrompt: (response: string) => Promise<void>;
    preflightGetVisualHomeImage: () => Promise<string | null>;
    preflightGetNozzleOffsetCalibrationImage: () => Promise<string | null>;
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
        flight_progress: null,
        preflight: {
            mechanical_home_checked: false,
            visual_home_checked: false,
            nozzle_offsets_checked: false,
            feeders_checked: false,
            boards_checked: false,
            complete: false,
            prompt: null,
        },
        /* actions */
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
        preflightAnswerPrompt: async (response: string) => {
            await connectionCall("dogfood.preflight.answer_prompt", { response });
            await get().getUIState();
        },
        preflightGetVisualHomeImage: async () => {
            return await connectionCall<string | null>("dogfood.preflight.get_visual_home_image");
        },
        preflightGetNozzleOffsetCalibrationImage: async () => {
            return await connectionCall<string | null>("dogfood.preflight.get_nozzle_offset_calibration_image");
        },
    };
});

export function getPreflightPromptMessage(prompt: PreflightPrompt | null): string {
    if (!prompt) {
        return "Prompt is empty.";
    }
    const message_fn = humanPreflightPrompts[prompt.message] ?? ((_) => `Unknown prompt ${prompt.message}`);

    return message_fn(prompt.context);
}

const humanPreflightPrompts: Record<string, (context: PreflightPromptContext) => string> = {
    ask_physical_home: (context: PreflightPromptContext) =>
        "Machine must be physically homed. Confirm that the nozzles are at a safe position before continuing.",
    ask_visual_home: (context: PreflightPromptContext) =>
        "The machine has been visually homed. Do you want to redo it?",
    confirm_visually_homed: (context: PreflightPromptContext) =>
        "The machine has visually homed. Check that the homing fiducial is centered.",
    ask_check_nozzle_offsets: (context: PreflightPromptContext) => "Would you like to check the nozzle offsets?",
    confirm_nozzle_offset: (context: PreflightPromptContext) =>
        `The ${context["nozzle"]} nozzle offset has been measured. Check that the nozzle is centered.`,
    ask_check_feeders: (context: PreflightPromptContext) => "Would you like to check the feeders?",
    ask_feeder_not_present: (context: PreflightPromptContext) =>
        `Feeder ${context["feeder"]} is not present, check it and retry to continue.`,
    ask_check_feeder_location: (context: PreflightPromptContext) =>
        `Would you like to check the pick location for ${context["feeder"]}?`,
    confirm_feeder_location: (context: PreflightPromptContext) =>
        `Confirm that ${context["nozzle"]} is above the pick location for ${context["feeder"]}.`,
    ask_check_boards: (context: PreflightPromptContext) => "Would you like to check the board locations?",
    ask_check_board_pose: (context: PreflightPromptContext) =>
        `Would you like check the location for ${context["board"]}?`,
    confirm_fiducial_location: (context: PreflightPromptContext) =>
        `Confirm that fiducial ${context["fiducial_reference"]} for ${context["board"]} is centered.`,
};
