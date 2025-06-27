/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";
import { connectionCall, subscribeOnConnect } from "@glimmer/stores/connection";

export type UIState = {
    config: Config;
    machine: MachineUIState;
    current_activity: "empty" | "default" | "preflight" | "flight";
    preflight: PreflightUIState;
    flight: FlightUIState;
};

type Vec3 = [number, number, number];
type Vec2 = [number, number];

export type MachineUIState = {
    connected: boolean;
    mechanically_homed: boolean;
    visually_homed: boolean;
    homing_fiducial_position: Vec2;
    bottom_camera_position: Vec2;
    head_position: Vec2;
    left_nozzle: MachineNozzleUIState;
    right_nozzle: MachineNozzleUIState;
};

export type MachineNozzleUIState = {
    position: Vec3;
    rotation: number;
    offset: Vec2;
};

export type PreflightUIState = {
    prompt: PromptState;
    action: Action | null;
    progression: Progression;
    jogger: JoggerState | null;
    measurement: MeasurementState | null;
    check_nozzles: CheckNozzlesState;
    check_feeders: CheckFeedersState;
    check_boards: CheckBoardsState;
};

export type PromptState = {
    message?: string | null;
    options?: string[] | null;
};

export type Action = {
    name: string;
    function_name?: string;
    state?: string;
    context?: Record<string, any>;
};

export type Progression = {
    check_mechanical_home: ProgressionStatus;
    check_visual_home: ProgressionStatus;
    check_nozzles: ProgressionStatus;
    check_feeders: ProgressionStatus;
    check_boards: ProgressionStatus;
    check_flight: ProgressionStatus;
};

export type ProgressionStatus = "not_run" | "pending" | "complete" | "skipped";

export type JoggerState = {
    type: "head_xy" | "nozzle_xy" | "nozzle_xyz" | "pick_xyz" | "part_xyr";
    nozzle?: string | null;
    xyz: [number, number, number];
    r: number;
    was_jogged: boolean;
};

export type MeasurementState = {
    camera: "bottom" | "top";
    position: [number, number];
    error: string | null;
    has_image: boolean;
};

export type CheckNozzlesState = {
    nozzles: Record<string, NozzleToCheck>;
    nozzle?: NozzleToCheck | null;
};

export type NozzleToCheck = {
    name: "left" | "right";
    offset: [number, number] | null;
    was_checked: boolean;
};

export type CheckFeedersState = {
    feeders: Record<string, FeederToCheck>;
    feeder?: FeederToCheck | null;
    nozzle?: "left" | "right" | null;
};

export type FeederToCheck = {
    name: string;
    is_present: boolean;
    pick_xyz: [number, number, number] | null;
    part_name: string | null;
    nozzle: "left" | "right";
    was_checked: boolean;
};

export type CheckBoardsState = {
    boards: Record<string, BoardToCheck>;
    board?: BoardToCheck | null;
    fiducial?: FiducialToCheck | null;
};

export type BoardToCheck = {
    name: string;
    fiducials: string[];
    measured_fiducials: string[];
    rough_pose: any; // TODO: Add type for board pose
    measured_pose: any;
    was_checked: boolean;
};

export type FiducialToCheck = {
    board_name: string;
    name: string;
    diameter: number;
    light_sensitivity: number;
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
    fiducials: Record<string, FiducialConfig>;
    placements: Record<string, PlacementConfig>;
    rough_position: [number, number];
    rough_rotation: number; // TODO: Is this correct?

    use_visual_positioning: boolean;
};

export type FiducialConfig = {
    reference: string;
    position: [number, number];
    diameter: number;
    light_sensitivity: number;
    is_enabled: boolean;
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

export type FlightUIState = {
    complete: boolean;
    action: Action | null;
    prompt: PromptState;
    jogger?: JoggerState | null;
    measurement?: FlightMeasurementState | null;
    context: ProgressContext;
};

export type ProgressContext = {
    board_name?: string | null;
    placement_reference?: string | null;
    part_name?: string | null;
    nozzle?: string | null;
    feeder_name?: string | null;
    pick_xyz?: [number, number, number] | null;
    place_xyz?: [number, number, number] | null;
};

export type FlightMeasurementState = {
    error: string | null;
    has_image: boolean;
};

export type DogfoodState = UIState;

export type DogfoodActions = {
    initialize: () => void;
    getUIState: () => Promise<UIState>;
    setBoardEnabled: (board_name: string, enabled: boolean) => Promise<void>;
    setFiducialEnabled: (board_name: string, fiducial_name: string, enabled: boolean) => Promise<void>;
    setPlacementEnabled: (board_name: string, placement_reference: string, enabled: boolean) => Promise<void>;
    setFeederEnabled: (feeder_name: string, enabled: boolean) => Promise<void>;
    setFeederPart: (feeder_name: string, part_name: string) => Promise<void>;
    setFeederPickXYZ: (feeder_name: string, pick_xyz: [number, number, number]) => Promise<void>;
    startPreflight: () => Promise<void>;
    preflightCancel: () => Promise<void>;
    preflightAnswerPrompt: (response: string) => Promise<void>;
    preflightJogXY: (xy: [number, number]) => Promise<void>;
    preflightJogXYZ: (xyz: [number, number, number]) => Promise<void>;
    preflightJogSafeZ: () => Promise<void>;
    preflightSetFiducialDetectionOptions: (options: { diameter: number; light_sensitivity: number }) => Promise<void>;
    flightCancel: () => Promise<void>;
    flightAdvance: () => Promise<void>;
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
        machine: {
            connected: false,
            mechanically_homed: false,
            visually_homed: false,
            homing_fiducial_position: [0, 0],
            bottom_camera_position: [0, 0],
            head_position: [0, 0],
            left_nozzle: {
                position: [0, 0, 0],
                rotation: 0,
                offset: [0, 0],
            },
            right_nozzle: {
                position: [0, 0, 0],
                rotation: 0,
                offset: [0, 0],
            },
        },
        preflight: {
            prompt: {},
            action: null,
            progression: {
                check_mechanical_home: "not_run",
                check_visual_home: "not_run",
                check_nozzles: "not_run",
                check_feeders: "not_run",
                check_boards: "not_run",
                check_flight: "not_run",
            },
            jogger: null,
            measurement: null,
            check_nozzles: {
                nozzles: {},
            },
            check_feeders: {
                feeders: {},
            },
            check_boards: {
                boards: {},
            },
        },
        flight: {
            complete: false,
            action: null,
            prompt: {},
            measurement: null,
            jogger: null,
            context: {},
        },
        /* actions */
        initialize: () => {
            subscribeOnConnect<[UIState]>(
                "dogfood.on_ui_state_changed",
                ([ui_state]) => {
                    set(ui_state);
                },
                async () => {
                    await get().getUIState();
                },
            );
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
        },
        setFiducialEnabled: async (board_name: string, fiducial_name: string, enabled: boolean) => {
            await connectionCall("dogfood.default.set_fiducial_enabled", {
                board_name,
                fiducial_name,
                enabled,
            });
        },
        setPlacementEnabled: async (board_name: string, placement_reference: string, enabled: boolean) => {
            await connectionCall("dogfood.default.set_placement_enabled", {
                board_name,
                placement_reference,
                enabled,
            });
        },
        setFeederEnabled: async (feeder_name: string, enabled: boolean) => {
            await connectionCall("dogfood.default.set_feeder_enabled", {
                feeder_name,
                enabled,
            });
        },
        setFeederPart: async (feeder_name: string, part_name: string) => {
            await connectionCall("dogfood.default.set_feeder_part", {
                feeder_name,
                part_name,
            });
        },
        setFeederPickXYZ: async (feeder_name: string, pick_xyz: [number, number, number]) => {
            await connectionCall("dogfood.default.set_feeder_pick_xyz", {
                feeder_name,
                pick_xyz,
            });
        },
        startPreflight: async () => {
            await connectionCall("dogfood.default.start_preflight", {});
        },
        /* Preflight activity */
        preflightCancel: async () => {
            await connectionCall("dogfood.preflight.cancel", {});
        },
        preflightAnswerPrompt: async (response: string) => {
            await connectionCall("dogfood.preflight.answer_prompt", { response });
        },
        preflightJogXY: async (xy: [number, number]) => {
            await connectionCall("dogfood.preflight.jog_xy", { xy });
        },
        preflightJogXYZ: async (xyz: [number, number, number]) => {
            await connectionCall("dogfood.preflight.jog_xyz", { xyz });
        },
        preflightJogSafeZ: async () => {
            await connectionCall("dogfood.preflight.jog_safe_z", {});
        },
        preflightSetFiducialDetectionOptions: async ({ diameter, light_sensitivity }) => {
            await connectionCall("dogfood.preflight.set_fiducial_detection_options", { diameter, light_sensitivity });
        },
        /* Flight activity */
        flightCancel: async () => {
            await connectionCall("dogfood.flight.cancel", {});
        },
        flightAdvance: async () => {
            await connectionCall("dogfood.flight.advance", {});
        },
        flightGetProgress: async () => {
            return await connectionCall("dogfood.flight.get_progress", {});
        },
        flightAnswerPrompt: async (response: string) => {
            await connectionCall("dogfood.flight.answer_prompt", { response });
        },
    };
});
