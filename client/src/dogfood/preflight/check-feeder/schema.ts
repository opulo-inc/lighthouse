/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec3 } from "@glimmer/dogfood/common/geometry";

/* See host/src/glimmer/dogfood/app/preflight/check_feeder/schema.py */
export type CheckFeeder = {
    state:
        | "initial"
        | "checking_presence"
        | "not_present"
        | "present"
        | "moving_to_pick_position"
        | "checking_pick_position"
        | "ready"
        | "done";
    name: string;
    part: string;
    nozzle: string;
    pick_position: Vec3 | null;
    feed_distance_mm: number;
    rotation_in_tape: number;
    photon_address: number | null;
    is_present: boolean;
    is_confirmed: boolean;
    is_optional: boolean;
    was_started: boolean;
    was_completed: boolean;
    was_skipped: boolean;
    was_cancelled: boolean;
    is_done: boolean;
};
