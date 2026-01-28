/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import type { XYMeasurement } from "../common/measurement-schema";
import type { MeasureFiducialOptions } from "../visual-home/schema";

/* See host/src/glimmer/dogfood/app/preflight/boards/rpc.py */

export type Check = {
    state: "initial" | "checking_boards" | "ready" | "done";
    current_board: string | null;
    boards: BoardCheckWithoutFiducials[];
    is_optional: boolean;
    is_all_boards_done: boolean;
    is_done: boolean;
    outcome: "not_done" | "skipped" | "completed";
};

export type BoardCheckWithoutFiducials = {
    name: string;
    position: Vec2;
    rotation: number;
    state: "initial" | "checking_fiducials" | "ready" | "done";
    num_fiducials: number;
    is_optional: boolean;
    is_all_fiducials_done: boolean;
    is_ready_for_flight: boolean;
    has_calculated_pose: boolean;
    is_done: boolean;
    outcome: "not_done" | "skipped" | "completed";
};

export type BoardCheck = {
    name: string;
    position: Vec2;
    rotation: number;
    state: "initial" | "checking_fiducials" | "ready" | "done";
    is_optional: boolean;
    is_all_fiducials_done: boolean;
    is_ready_for_flight: boolean;
    has_calculated_pose: boolean;
    is_done: boolean;
    outcome: "not_done" | "skipped" | "completed";

    current_fiducial: string | null;
    fiducials: FiducialCheck[];
};

export type FiducialCheck = {
    name: string;
    board_name: string;
    board_position: Vec2;
    state:
        | "initial"
        | "started"
        | "moving_to_initial"
        | "moved_to_initial"
        | "measuring"
        | "measured"
        | "failed"
        | "modified"
        | "done";
    initial_position: Vec2 | null;
    position: Vec2 | null;
    options: MeasureFiducialOptions;
    result: XYMeasurement | null;
    is_optional: boolean;
    was_manual: boolean;
    is_done: boolean;
    outcome: "not_done" | "skipped" | "completed";
};
