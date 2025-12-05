/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { ExceptionInfo } from "@glimmer/dogfood/common/exception-info";
import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import type { Result } from "@glimmer/dogfood/common/result";
import type { JoggerXY } from "../common/jogger";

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

// TODO: MOVE ME

export type MeasureFiducialOptions = {
    light_sensitivity: number;
    diameter: number;
    margin: number;
};

export type XYMeasurementResult = Result<XYMeasurement, MeasureError>;

export type XYMeasurement = {
    value: Vec2;
    image: string | null;
};

export type MeasureError = {
    message: string;
    image: string | null;
    error: ExceptionInfo | null;
};
