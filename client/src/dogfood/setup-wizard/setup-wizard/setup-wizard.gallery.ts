/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./setup-wizard";
import { store, type SetupWizard } from "./store";

import { mapValues } from "@glimmer/common/object";

const exampleData: SetupWizard = {
    current_step: "mechanical_home",
    steps: [
        { name: "machine_connection", state: "completed" },
        { name: "camera_connection", state: "completed" },
        { name: "basic_settings", state: "completed" },
        { name: "mechanical_home", state: "completed" },
        { name: "visual_home", state: "completed" },
        { name: "primary_nozzle", state: "skipped" },
        { name: "bottom_camera", state: "completed" },
        { name: "secondary_nozzle", state: "completed" },
        { name: "review", state: "not_done" },
    ],
    outcome: "not_done",
    is_cancelled: false,
    is_completed: false,
    is_done: false,
};

const entries = mapValues(
    {
        example: exampleData,
    },
    (data) => ({
        setup() {
            store.set(store.getInitial());
            store.set(data as unknown as SetupWizard);
        },
        render() {
            return html`<df-setup-wizard></df-setup-wizard>`;
        },
    }),
);

export default entries satisfies GalleryEntries;
