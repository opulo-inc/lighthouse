/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec3 } from "@glimmer/dogfood/common/geometry";
import type { MeasureNozzleOptions } from "../common/measure-nozzle-options";
import type { ScalarMeasurementResult, XYMeasurementResult } from "../common/measurement-schema";

/* See host/src/glimmer/dogfood/app/preflight/bottom_camera/rpc.py */

export type Check = {
    state:
        | "initial"
        | "started"
        | "moving_to_initial"
        | "moved_to_initial"
        | "measuring_position"
        | "position_measured"
        | "position_failed"
        | "position_modified"
        | "position_confirmed"
        | "measuring_pixels_per_mm"
        | "pixels_per_mm_measured"
        | "pixels_per_mm_failed"
        | "done";
    initial_position: Vec3;
    initial_pixels_per_mm: number;
    position: Vec3;
    pixels_per_mm: number;
    options: MeasureNozzleOptions;
    position_result: XYMeasurementResult | null;
    pixels_per_mm_result: ScalarMeasurementResult | null;
    is_done: boolean;
    outcome: "not_done" | "skipped" | "completed";
};
