/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/rpc/controller";

import createBottomCameraStore from "../../checks/bottom-camera/store";
import createPrimaryNozzleStore from "../../checks/primary-nozzle/store";
import createSecondaryNozzleStore from "../../checks/secondary-nozzle/store";
import createVisualHomeStore from "../../checks/visual-home/store";
import type { Step, Wizard } from "./schema";
export type { Step, Wizard };

const { store, query, mutate } = create<Wizard>("preflight", {
    current_step: null,
    steps: [],
    outcome: "not_done",
    state: "initial",
    is_cancelled: false,
    is_completed: false,
    is_done: false,
});

export { store };

export const actions = {
    async get() {
        return await query<Wizard>("get");
    },
    async cancel() {
        return await mutate("cancel");
    },
};

export const visualHomeStore = createVisualHomeStore("preflight.visual_home");
export const primaryNozzleStore = createPrimaryNozzleStore("preflight.primary_nozzle");
export const secondaryNozzleStore = createSecondaryNozzleStore("preflight.secondary_nozzle");
export const bottomCameraStore = createBottomCameraStore("preflight.bottom_camera");
