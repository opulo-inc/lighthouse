/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./setup-wizard";
import { store, type Wizard } from "./store";

import { mapValues } from "@glimmer/common/object";

const exampleData: Wizard = {
    current_step: "mechanical_home",
    steps: [
        { name: "machine_connection", outcome: "completed", state: "done", is_done: true },
        { name: "camera_connection", outcome: "completed", state: "done", is_done: true },
        { name: "basic_settings", outcome: "completed", state: "done", is_done: true },
        { name: "mechanical_home", outcome: "completed", state: "done", is_done: true },
        { name: "visual_home", outcome: "completed", state: "done", is_done: true },
        { name: "primary_nozzle", outcome: "skipped", state: "done", is_done: true },
        { name: "bottom_camera", outcome: "completed", state: "done", is_done: true },
        { name: "secondary_nozzle", outcome: "completed", state: "done", is_done: true },
        { name: "review", outcome: "not_done", state: "in_progress", is_done: false },
    ],
    state: "in_progress",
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
            store.set(data as unknown as Wizard);
        },
        render() {
            return html`<df-setup-wizard></df-setup-wizard>`;
        },
    }),
);

export default entries satisfies GalleryEntries;
