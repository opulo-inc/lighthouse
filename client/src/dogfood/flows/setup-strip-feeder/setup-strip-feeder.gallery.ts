/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/lit";

import "./setup-strip-feeder";

import { store as stripStore } from "@glimmer/dogfood/feeders/strip/store";
import { store as jobStore } from "@glimmer/dogfood/job/store";
import { store } from "./store";

const entries = {
    default: {
        setup() {
            jobStore.set({
                parts: [
                    {
                        name: "part1",
                        thickness: 1,
                        size: [1, 2],
                        nozzle: "left",
                        light_sensitivity: 1,
                        rotation_in_tape: 0,
                        use_visual_align: true,
                    },
                    {
                        name: "part2",
                        thickness: 1,
                        size: [1, 2],
                        nozzle: "right",
                        light_sensitivity: 1,
                        rotation_in_tape: 45,
                        use_visual_align: true,
                    },
                ],
            });
            store.set(store.getInitial());
            store.set({ state: "set_config", feeder_name: "example" });
            stripStore.set({
                feeders: {
                    example: {
                        type: "strip",
                        name: "example",
                        part: null,
                        position: null,
                        rotation: 0,
                        is_enabled: true,
                        is_configured: false,
                        validation_errors: {
                            part: "part not set",
                            position: "position not set",
                        },
                        is_confirmed: false,
                        is_exhausted: false,
                        last_feed_result: null,
                        is_ready: false,
                        initial_part_rotation: 0,
                        nozzle: "left",
                        rotation_in_tape: 0,
                        mode: "strip",
                        step_distance: [1, 2],
                        major_step_distance: null,
                        stride: 0,
                        total: 20,
                        count: 0,
                    },
                },
            });
        },
        render() {
            return html`<df-setup-strip-feeder></df-setup-strip-feeder>`;
        },
    },
};
export default entries;
