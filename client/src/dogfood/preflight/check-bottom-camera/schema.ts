/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec3 } from "@glimmer/dogfood/common/geometry";
import type { JoggerXYZ } from "../common/jogger";
import type { MeasureNozzleOptions } from "../common/measure-nozzle-options";
import type { ScalarMeasurementResult, XYMeasurementResult } from "../common/measurement-schema";

/* See host/src/glimmer/dogfood/app/preflight/check_bottom_camera/schema.py */

export type State = {
    check: CheckBottomCamera;
    jogger: JoggerXYZ;
};

export type CheckBottomCamera = {
    state:
        | "initial"
        | "prepared"
        | "moving_to_start"
        | "moved_to_start"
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
    was_skipped: boolean;
};
