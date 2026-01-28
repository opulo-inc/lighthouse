/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./preflight";
import { store, type Preflight } from "./store";

import { mapValues } from "@glimmer/common/object";

const exampleData: Preflight = {
    current_step: "boards",
    steps: [
        { name: "mechanical_home", state: "completed" },
        { name: "visual_home", state: "completed" },
        { name: "primary_nozzle", state: "skipped" },
        { name: "bottom_camera", state: "completed" },
        { name: "secondary_nozzle", state: "completed" },
        { name: "feeders", state: "skipped" },
        { name: "boards", state: "in_progress" },
        { name: "review", state: "not_started" },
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
            store.set(data as unknown as Preflight);
        },
        render() {
            return html`<df-preflight></df-preflight>`;
        },
    }),
);

export default entries satisfies GalleryEntries;
