/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { createExamples, examplesToEntries, setupExample } from "@glimmer/dogfood/common/gallery";
import { store as feedersStore } from "@glimmer/dogfood/feeders/store";
import { store as jobStore } from "@glimmer/dogfood/job/store";
import { html } from "@glimmer/lit";

import "./review";
import type { Flow } from "./schema";
import { store } from "./store";

import examplesJson from "glob:./example-data/**/*.json";

const entries = examplesToEntries(createExamples<Flow>(examplesJson), ({ data }) => ({
    setup() {
        feedersStore.set(feedersStore.getInitial());
        feedersStore.set({
            feeders: [
                {
                    name: "photon:1",
                    type: "photon",
                    part: "example-part",
                    position: [1, 2, 3],
                    rotation: 90,
                    is_enabled: true,
                    is_configured: true,
                    is_ready: true,
                    is_confirmed: false,
                    is_exhausted: false,
                    nozzle: "left",
                },
                {
                    name: "strip:1",
                    type: "strip",
                    part: "example-part",
                    position: [1, 2, 3],
                    rotation: 90,
                    is_enabled: true,
                    is_configured: true,
                    is_ready: true,
                    is_confirmed: false,
                    is_exhausted: false,
                    nozzle: "left",
                },
            ],
        });
        jobStore.set(jobStore.getInitial());
        jobStore.set({
            parts: [
                {
                    name: "example-part",
                    thickness: 1.0,
                    size: [1, 2],
                    nozzle: "left",
                    light_sensitivity: 1.0,
                    rotation_in_tape: 90,
                    use_visual_align: true,
                },
            ],
            boards: [
                {
                    name: "example-board",
                    position: [10, 10],
                    is_enabled: true,
                    rotation: 45,
                    is_pose_confirmed: true,
                    fiducials: [
                        {
                            board_name: "example-board",
                            name: "fiducial-1",
                            is_enabled: true,
                            position: [10, 20],
                            light_sensitivity: 1.0,
                            world_position: [20, 30],
                            diameter: 0.75,
                        },
                    ],
                    placements: [
                        {
                            board_name: "example-board",
                            name: "placement-1",
                            is_enabled: true,
                            part: "example-part",
                            nozzle: "left",
                            value: "1",
                            package: "example-package",
                            position: [10, 20],
                            rotation: 90,
                            world_position: [20, 30],
                            world_rotation: 90,
                            is_placeable: true,
                        },
                    ],
                },
            ],
        });
        setupExample(store, data);
    },
    render() {
        return html`<pf-review></pf-review>`;
    },
}));

export default entries;
