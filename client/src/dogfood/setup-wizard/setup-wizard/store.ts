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

const { store, query, mutate } = create<Wizard>("setup_wizard", {
    current_step: null,
    steps: [],
    state: "initial",
    outcome: "not_done",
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

export const visualHomeStore = createVisualHomeStore("setup_wizard.visual_home");
export const primaryNozzleStore = createPrimaryNozzleStore("setup_wizard.primary_nozzle");
export const secondaryNozzleStore = createSecondaryNozzleStore("setup_wizard.secondary_nozzle");
export const bottomCameraStore = createBottomCameraStore("setup_wizard.bottom_camera");
