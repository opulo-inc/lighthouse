/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/* See host/src/glimmer/dogfood/app/preflight/preflight/schema.py */

export type Preflight = {
    current_step: string | null;
    steps: StepRecord[];
};

export type StepRecord = {
    name: string;
    state: "not_started" | "in_progress" | "skipped" | "completed";
};
