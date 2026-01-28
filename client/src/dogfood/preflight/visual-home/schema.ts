/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import type { FiducialOptions, XYResult } from "../common/measurement";

/* See host/src/glimmer/dogfood/app/preflight/visual_home/rpc.py */

export type Check = {
    state:
        | "initial"
        | "started"
        | "moving_to_initial"
        | "moved_to_initial"
        | "measuring"
        | "measured"
        | "failed"
        | "modified"
        | "done";
    position: Vec2 | null;
    initial_position: Vec2 | null;
    measured_position: Vec2 | null;
    options: FiducialOptions;
    result: XYResult | null;
    is_optional: boolean;
    was_manual: boolean;
    is_done: boolean;
    outcome: "not_done" | "completed" | "skipped";
};
