/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { CheckFeeder } from "../check-feeder/schema";

/* See host/src/glimmer/dogfood/app/preflight/check_feeders/schema.py */

export type CheckFeeders = {
    state: "initial" | "preparing" | "prepared" | "checking_feeders" | "ready" | "done";
    current_check_feeder: string | null;
    check_feeders: CheckFeeder[];
    is_optional: boolean;
    is_all_checks_done: boolean;
    is_ready_for_flight: boolean;
    was_started: boolean;
    was_completed: boolean;
    was_skipped: boolean;
    was_cancelled: boolean;
    is_done: boolean;
};
