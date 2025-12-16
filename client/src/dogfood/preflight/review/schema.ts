/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

// TODO: Pull this up into a common schema
import type { Vec2, Vec3 } from "@glimmer/dogfood/common/geometry";
import type { Board, Feeder, Fiducial, Job, Placement } from "@glimmer/dogfood/job/schema";

/* See host/src/glimmer/dogfood/app/preflight/review/schema.py */

export type { Board, Feeder, Fiducial, Job, Placement };

export type ViewableItem = "visual_home" | "bottom_camera" | Feeder | Fiducial | Placement;

export type ViewableItemKey =
    | "visual_home"
    | "bottom_camera"
    | ["feeder", string]
    | ["fiducial", string, string]
    | ["placement", string, string];

export type ItemView = "head" | ["nozzle", string];

export type CalibrationInfo = {
    visual_home_position: Vec2;
    bottom_camera_position: Vec3;
    bottom_camera_pixels_per_mm: number;
    primary_nozzle_offset: Vec3;
    secondary_nozzle_offset: Vec3;
    workplane_z: number;
};

export type Review = {
    job: Job;
    state: "initial" | "ready" | "viewing_item" | "done";
    current_view: ItemView | null;
    current_item_key: ViewableItemKey | null;
    current_item: ViewableItem | null;
    calibration_info: CalibrationInfo;
    was_started: boolean;
    was_completed: boolean;
    was_skipped: boolean;
    was_cancelled: boolean;
    is_done: boolean;
};
