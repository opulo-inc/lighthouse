/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2, Vec3 } from "@glimmer/dogfood/common/geometry";
import type { Result } from "@glimmer/dogfood/common/result";

/* See host/src/glimmer/dogfood/app/flight/rpc.py */

export type Flight = {
    runner_state: RunnerState;
    pause_point: PausePoint | FailurePoint | null;
    pause_points: PausePoint[];
    state: State;
    outcome: Outcome | null;
    boards: Board[];
    current_board: string | null;
    current_board_state: BoardState | null;
    current_placement: string | null;
    current_placement_state: PlacementState | null;
    last_action: LastAction | null;
    next_action: NextAction | null;
};

export type State = "not_started" | "in_progress" | "done";

export type Outcome = "cancelled" | "partially_completed" | "completed";

export type RunnerState =
    | "initial"
    | "starting"
    | "running"
    | "pausing"
    | "paused"
    | "resuming"
    | "stopping"
    | "errored"
    | "stopped";

export type PausePoint = {
    board: string | null;
    placement: string | null;
    part: string | null;
    state: PauseableState;
};

type PauseableState =
    | "started"
    | "feed_failed"
    | "fed"
    | "pick_failed"
    | "picked"
    | "align_failed"
    | "aligned"
    | "placed"
    | "discarded"
    | "done";

export type FailurePoint = {
    board: string;
    placement: string;
    part: string;
    state: PlacementState;
};

export type LastAction = {
    type: LastActionType;
    board: string | null;
    placement: string | null;
    description: string;
};

export type LastActionType =
    | "started_flight"
    | "started_board"
    | "started_placement"
    | "fed_placement"
    | "picked_placement"
    | "aligned_placement"
    | "placed_placement"
    | "discarded_placement"
    | "failed_placement"
    | "cancelled_placement"
    | "finished_placement"
    | "finished_board"
    | "cancelled_board"
    | "finished_flight"
    | "cancelled_flight"
    | "placement_done"
    | "board_done"
    | "flight_done";

export type NextAction = {
    type: NextActionType;
    board: string | null;
    placement: string | null;
    description: string;
};

export type NextActionType =
    | "none"
    | "transient"
    | "invalid"
    | "start_flight"
    | "start_board"
    | "start_placement"
    | "feed"
    | "pick"
    | "align"
    | "place"
    | "fail"
    | "finish_placement"
    | "next_placement"
    | "finish_board"
    | "next_board"
    | "finish_flight";

export type Board = {
    name: string;
    state: BoardState;
    outcome: BoardOutcome;
    placements: Placement[];
};

export type BoardState = "not_started" | "in_progress" | "done";
export type BoardOutcome = "cancelled" | "partially_completed" | "completed";

export type Placement = {
    board_name: string;
    name: string;
    part: string;
    nozzle: string;
    rotation_in_tape: number;
    world_position: Vec2;
    world_rotation: number;
    state: PlacementState;
    outcome: PlacementOutcome | null;
    failed_reason: FailedReason;
    feed_result: FeedResult | null;
    pick_position: Vec3 | null;
    feeder_name: string | null;
    fed_part: FedPart | null;
    feed_count: number;
    pick_result: Result<null> | null;
    pick_count: number;
    detection_options: DetectionOptions;
    aligned_part: AlignedPart | null;
    align_result: AlignResult | null;
    align_count: number;
    discard_count: number;
};

export type PlacementState =
    | "not_started"
    | "started"
    | "feeding"
    | "feed_failed"
    | "fed"
    | "picking"
    | "pick_failed"
    | "picked"
    | "aligning"
    | "align_failed"
    | "align_review"
    | "aligned"
    | "placing"
    | "placed"
    | "discarding"
    | "discarded"
    | "done";

export type PlacementOutcome = "cancelled" | "failed" | "placed";

export type FailedReason = "feed" | "pick" | "align" | "operator";

export type FedPart = {
    feeder_type: string;
    feeder_name: string;
    part_name: string;
    pick_position: Vec3;
};

export type FeedResult = Result<FedPart>;

export type DetectionOptions = {
    light_sensitivity: number;
    diameter: number;
};

export type AlignedPart = {
    source: AlignedPartSource;
    reference: Vec3;
    position: Vec3;
    offset: Vec3;
    rotation: number;
    detection_options: DetectionOptions | null;
    image_url: string | null;
};

export type AlignedPartSource = "visual" | "operator";

export type AlignResult = Result<AlignedPart>;
