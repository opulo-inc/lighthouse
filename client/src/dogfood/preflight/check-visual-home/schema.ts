/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import type { JoggerXY } from "../common/jogger";
import type { MeasureFiducialOptions } from "../common/measure-fiducial-options";
import type { MeasureError, XYMeasurementResult } from "../common/measurement-schema";

export type { JoggerXY, MeasureError, MeasureFiducialOptions, XYMeasurementResult };

/* See host/src/glimmer/dogfood/app/preflight/check_visual_home/schema.py */

export type State = {
    check: CheckVisualHome;
    jogger: JoggerXY;
};

export type CheckVisualHome = {
    state:
        | "initial"
        | "prepared"
        | "moving_to_start"
        | "moved_to_start"
        | "measuring"
        | "measured"
        | "errored"
        | "modified"
        | "done";
    initial_position: Vec2 | null;
    position: Vec2 | null;
    options: MeasureFiducialOptions;
    result: XYMeasurementResult | null;
    is_optional: boolean;
    was_skipped: boolean;
    was_manual: boolean;
};
