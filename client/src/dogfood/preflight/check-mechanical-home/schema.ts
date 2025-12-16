/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Result } from "@glimmer/dogfood/common/result";

/* See host/src/glimmer/dogfood/app/preflight/check_mechanical_home/schema.py */

export type CheckMechanicalHome = {
    is_optional: boolean;
    state: "initial" | "preparing" | "prepared" | "homing" | "errored" | "homed" | "done";
    result: Result<null> | null;
    was_started: boolean;
    was_completed: boolean;
    was_skipped: boolean;
    was_cancelled: boolean;
    is_done: boolean;
};
