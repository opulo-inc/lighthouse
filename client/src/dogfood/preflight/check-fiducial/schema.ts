/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import type { MeasureFiducialOptions } from "../common/measure-fiducial-options";
import type { MeasureError, XYMeasurementResult } from "../common/measurement-schema";

/* See host/src/glimmer/dogfood/app/preflight/check_fiducial/schema.py */

export type { MeasureError, MeasureFiducialOptions, XYMeasurementResult };

export type CheckFiducial = {
    name: string;
    board_name: string;
    board_position: Vec2;
    state:
        | "initial"
        | "prepared"
        | "moving_to_start"
        | "moved_to_start"
        | "measuring"
        | "measured"
        | "failed"
        | "modified"
        | "done";
    initial_position: Vec2 | null;
    position: Vec2 | null;
    options: MeasureFiducialOptions;
    result: XYMeasurementResult | null;
    is_optional: boolean;
    was_manual: boolean;
    was_started: boolean;
    was_completed: boolean;
    was_skipped: boolean;
    was_cancelled: boolean;
    is_done: boolean;
};
