/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2, Vec3 } from "@glimmer/dogfood/common/geometry";
import type { Result } from "@glimmer/dogfood/common/result";
import type { ExceptionInfo } from "../common/exception-info";
import type { Part } from "../job/schema";

/* See host/src/glimmer/dogfood/app/flight/rpc.py */

export type Timespan = {
    start_ms: number;
    end_ms: number | null;
    duration_ms: number | null;
};

export type Flight = {
    runner_state: RunnerState;
    pause_points: PausePoint[];
    pause_on_fail: boolean;
    paused_on: PausedOn | null;
    state: State;
    outcome: Outcome | null;
    timespan: Timespan | null;
    boards: Board[];
    current_board: string | null;
    current_board_state: BoardState | null;
    current_placement: Placement | null;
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
    type: PausePointType;
};

type PausePointType = "started" | "fed" | "picked" | "aligned" | "placed" | "discarded" | "failed";

export type PausedOn = {
    last_action: LastActionType;
    board: string;
    placement: string;
    pause_point: PausePoint;
};

export type LastAction = {
    type: LastActionType;
    board: string | null;
    placement: string | null;
    description: string;
    finished_ms: number | null;
};

export type LastActionType =
    | "done"
    | "started_flight"
    | "cancelled_flight"
    | "finished_flight"
    | "started_board"
    | "finished_board"
    | "cancelled_board"
    | "skipped_board"
    | "reset_board"
    | "started_placement"
    | "cancelled_placement"
    | "skipped_placement"
    | "failed_placement"
    | "finished_placement"
    | "reset_placement"
    | "started_feeding"
    | "fed"
    | "feed_failed"
    | "tookover_feed"
    | "confirmed_fed"
    | "abandoned_feed"
    | "started_picking"
    | "picked"
    | "pick_failed"
    | "tookover_pick"
    | "confirmed_picked"
    | "adjusted_pick_position"
    | "abandoned_pick"
    | "started_aligning"
    | "aligned"
    | "align_failed"
    | "tookover_align"
    | "confirmed_aligned"
    | "adjusted_align_options"
    | "adjusted_part_pose"
    | "abandoned_align"
    | "started_placing"
    | "placed"
    | "started_discarding"
    | "discarded";

export type NextAction = {
    type: NextActionType;
    board: string | null;
    placement: string | null;
    description: string;
};

export type NextActionType =
    | "none"
    | "invalid"
    | "transient"
    | "takeover"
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
    timespan: Timespan | null;
    placements: Placement[];
    is_done: boolean;
    is_skippable: boolean;
    is_cancellable: boolean;
    world_position: Vec2;
    world_rotation: number;
};

export type BoardState = "not_started" | "in_progress" | "done";
export type BoardOutcome = "cancelled" | "partially_completed" | "completed";

export type Placement = {
    board_name: string;
    name: string;

    part: Part;

    state: PlacementState;
    outcome: PlacementOutcome | null;
    failed_reason: FailedReason;
    timespan: Timespan | null;

    takeover_state: TakeoverState | null;
    takeover_reason: TakeoverState | null;

    feed_count: number;
    feeder_name: string | null;
    feed_result: FeedResult | null;
    feed_info: FeedInfo | null;
    feed_timespan: Timespan | null;

    pick_count: number;
    pick_position: Vec3 | null;
    pick_result: PickResult | null;
    picked_part: PickedPart | null;
    pick_timespan: Timespan | null;

    destination_pose: PlacementPose;
    target_part_pose: TargetPartPose | null;
    machine_align_count: number;
    machine_align_result: AlignResult | null;
    align_result: AlignResult | null;
    part_pose: PartPose | null;
    adjusted_part_pose: PartPose | null;
    detection_options: DetectionOptions;
    adjusted_detection_options: DetectionOptions | null;
    aligned_part: AlignedPart | null;
    align_timespan: Timespan | null;

    discard_count: number;
    is_discardable: boolean;
    is_skippable: boolean;
    is_cancellable: boolean;
};

export type PlacementState =
    | "not_started"
    | "started"
    | "feeding"
    | "feed_failed"
    | "operator_feed"
    | "fed"
    | "picking"
    | "pick_failed"
    | "operator_pick"
    | "picked"
    | "aligning"
    | "align_failed"
    | "operator_align"
    | "aligned"
    | "placing"
    | "placed"
    | "discarding"
    | "discarded"
    | "done";

export type PlacementOutcome = "cancelled" | "skipped" | "failed" | "placed";

export type FailedReason = "feed" | "pick" | "align";

export type TakeoverState = "feed" | "pick" | "align";

export type FeedInfo = {
    feeder_type: string;
    feeder_name: string;
    part: string;
    nozzle: string;
    pick_position: Vec3;
    initial_rotation: number;
};

export type FeedError = {
    message: string;
    reason: "unknown" | "operator" | "feeder";
    error: ExceptionInfo | null;
};

export type FeedResult = Result<FeedInfo, FeedError>;

export type PickedPart = {
    by: "machine" | "operator";
    position: Vec3 | null;
};

export type PickError = {
    message: string;
    reason: "unknown" | "operator" | "machine" | "vacuum";
    error: ExceptionInfo | null;
};

export type PickResult = Result<PickedPart, PickError>;

export type DetectionOptions = {
    light_sensitivity: number;
    diameter: number;
};

export type PlacementPose = {
    local_position: Vec2;
    local_rotation: number;
    world_position: Vec2;
    world_rotation: number;
};

export type TargetPartPose = {
    nozzle: string;
    thickness: number;
    destination_rotation: number;
    initial_rotation: number;
    estimated_nozzle_rotation: number;
};

export type PartPose = {
    target: TargetPartPose;
    reference_position: Vec3;
    head_position: Vec2;
    nozzle_position: Vec3;
    nozzle_rotation: number;
    offset_from_reference: Vec3;
    offset_from_head: Vec2;
};

export type AlignedPart = {
    by: "machine" | "operator";
    pose: PartPose;
    detection_options: DetectionOptions | null;
    image_url: string | null;
};

export type AlignError = {
    by: "machine" | "operator";
    message: string;
    pose?: PartPose | null;
    error?: ExceptionInfo | null;
    image_url?: string | null;
};

export type AlignResult = Result<AlignedPart, AlignError>;
