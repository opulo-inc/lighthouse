/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import type { CheckFiducial } from "../check-fiducial/schema";

/* See host/src/glimmer/dogfood/app/preflight/check_board/schema.py */

export type { CheckFiducial };

export type CheckBoard = {
    name: string;
    position: Vec2;
    rotation: number;
    state: "initial" | "checking_fiducials" | "ready" | "done";
    current_check_fiducial: string | null;
    check_fiducials: CheckFiducial[];
    is_optional: boolean;
    is_all_checks_done: boolean;
    is_ready_for_flight: boolean;
    has_calculated_pose: boolean;
    was_started: boolean;
    was_completed: boolean;
    was_skipped: boolean;
    was_cancelled: boolean;
    is_done: boolean;
};
