/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec3 } from "@glimmer/dogfood/common/geometry";
import type { MeasureNozzleOptions } from "../common/measure-nozzle-options";
import type { XYMeasurementResult } from "../common/measurement-schema";

/* See host/src/glimmer/dogfood/app/preflight/secondary_nozzle/rpc.py */

export type Check = {
    state:
        | "initial"
        | "started"
        | "moving_to_reference"
        | "moved_to_reference"
        | "measuring"
        | "measured"
        | "failed"
        | "modified"
        | "done";
    name: string;
    reference_position: Vec3;
    initial_offset: Vec3;
    initial_position: Vec3;
    position: Vec3;
    offset: Vec3;
    options: MeasureNozzleOptions;
    result: XYMeasurementResult | null;
    was_manual: boolean;
    is_done: boolean;
    outcome: "not_done" | "skipped" | "completed";
};
