/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Result } from "@glimmer/dogfood/common/result";

/* See host/src/glimmer/dogfood/app/preflight/check_mechanical_home/schema.py */

export type Check = {
    is_optional: boolean;
    state: "initial" | "preparing" | "prepared" | "homing" | "failed" | "homed" | "done";
    result: Result<null> | null;
    is_done: boolean;
    outcome: "not_done" | "completed" | "skipped";
};
