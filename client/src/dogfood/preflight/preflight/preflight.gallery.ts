/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./preflight";
import { store, type Wizard } from "./store";

import { mapValues } from "@glimmer/common/object";

const exampleData: Wizard = {
    current_step: "boards",
    steps: [
        { name: "mechanical_home", state: "done", outcome: "completed", is_done: true },
        { name: "visual_home", state: "done", outcome: "completed", is_done: true },
        { name: "primary_nozzle", state: "done", outcome: "skipped", is_done: true },
        { name: "bottom_camera", state: "done", outcome: "completed", is_done: true },
        { name: "secondary_nozzle", state: "done", outcome: "completed", is_done: true },
        { name: "feeders", state: "done", outcome: "skipped", is_done: true },
        { name: "boards", state: "in_progress", outcome: "not_done", is_done: false },
        { name: "review", state: "initial", outcome: "not_done", is_done: false },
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
            return html`<df-preflight></df-preflight>`;
        },
    }),
);

export default entries satisfies GalleryEntries;
