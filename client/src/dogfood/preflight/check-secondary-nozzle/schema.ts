/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2, Vec3 } from "@glimmer/dogfood/common/geometry";
import type { JoggerXY } from "../common/jogger";
import type { MeasureNozzleOptions } from "../common/measure-nozzle-options";
import type { XYMeasurementResult } from "../common/measurement-schema";

/* See host/src/glimmer/dogfood/app/preflight/check_secondary_nozzle/schema.py */

export type State = {
    check: CheckSecondaryNozzle;
    jogger: JoggerXY;
};

export type CheckSecondaryNozzle = {
    state:
        | "initial"
        | "prepared"
        | "moving_to_reference"
        | "moved_to_reference"
        | "measuring"
        | "measured"
        | "failed"
        | "modified"
        | "done";
    name: string;
    reference_position: Vec3;
    initial_offset: Vec2;
    initial_position: Vec3;
    position: Vec2;
    offset: Vec2;
    options: MeasureNozzleOptions;
    result: XYMeasurementResult | null;
    was_skipped: boolean;
    was_manual: boolean;
};
