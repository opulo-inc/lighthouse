/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/* See host/src/glimmer/dogfood/app/preflight/preflight/schema.py */

export type Preflight = {
    current_step: string | null;
    steps: Step[];
    outcome: "cancelled" | "completed" | "not_done";
    is_cancelled: boolean;
    is_completed: boolean;
    is_done: boolean;
};

export type Step = {
    name: string;
    state: "not_started" | "in_progress" | "skipped" | "completed";
};
