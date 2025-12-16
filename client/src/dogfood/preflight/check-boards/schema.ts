/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2 } from "@glimmer/dogfood/common/geometry";

/* See host/src/glimmer/dogfood/app/preflight/check_boards/schema.py */

export type CheckBoards = {
    state: "initial" | "checking_boards" | "ready" | "done";
    current_check_board: string | null;
    check_boards: CheckBoard[];
    was_skipped: boolean;
    is_optional: boolean;
    is_all_checks_done: boolean;
};

export type CheckBoard = {
    name: string;
    position: Vec2;
    rotation: number;
    state: "initial" | "checking_fiducials" | "ready" | "done";
    num_fiducials: number;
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
