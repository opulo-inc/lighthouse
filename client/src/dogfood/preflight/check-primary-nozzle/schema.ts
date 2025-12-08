/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec3 } from "@glimmer/dogfood/common/geometry";
import type { JoggerXYZ } from "../common/jogger";

/* See host/src/glimmer/dogfood/app/preflight/check_primary_nozzle/schema.py */

export type State = {
    check: CheckPrimaryNozzle;
    jogger: JoggerXYZ;
};

export type CheckPrimaryNozzle = {
    state: "initial" | "prepared" | "moving_to_reference" | "pending" | "done";
    name: string;
    reference_position: Vec3;
    initial_offset: Vec3;
    position: Vec3;
    initial_position: Vec3;
    offset: Vec3;
    was_skipped: boolean;
};
