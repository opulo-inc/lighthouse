/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import { createActivityStore } from "../../stores/framework";

export type Preflight = {
    current_step: StepName | null;
    steps: Step[];
};

export type StepName =
    | "mechanical_home"
    | "visual_home"
    | "primary_nozzle"
    | "bottom_camera"
    | "secondary_nozzle"
    | "feeders"
    | "boards"
    | "review";

export type Step = {
    name: StepName;
    state: "not_started" | "in_progress" | "completed" | "skipped";
};

export type Store = Preflight;

export const store = create<Store>(({ get, set }) => {
    createActivityStore<Preflight>("preflight").subscribe(({ state }) => set({ ...state }));

    return {
        current_step: null,
        steps: [],
    };
});
