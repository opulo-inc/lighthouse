/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec3 } from "@glimmer/dogfood/common/geometry";

/* See host/src/glimmer/dogfood/app/preflight/feeders/rpc.py */

export type Check = {
    state: "initial" | "checking_presence" | "checking_feeders" | "ready" | "done";
    current_feeder: string | null;
    feeders: FeederCheck[];
    is_optional: boolean;
    is_all_feeders_done: boolean;
    is_ready_for_flight: boolean;
    is_done: boolean;
    outcome: "not_done" | "skipped" | "completed";
};

export type FeederCheck = {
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
    is_done: boolean;
    outcome: "not_done" | "skipped" | "completed";
};
