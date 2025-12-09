/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec3 } from "@glimmer/dogfood/common/geometry";

/* See host/src/glimmer/dogfood/app/preflight/check_feeder/schema.py */

export type CheckFeeder = {
    state:
        | "presence_unknown"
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
};

export const emptyCheckFeeder = (): CheckFeeder => ({
    state: "presence_unknown",
    name: "",
    part: "",
    nozzle: "",
    pick_position: null,
    feed_distance_mm: 0,
    rotation_in_tape: 0,
    photon_address: null,
    is_present: false,
    is_confirmed: false,
    is_optional: false,
});
