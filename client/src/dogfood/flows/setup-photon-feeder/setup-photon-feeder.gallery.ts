/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/lit";

import "./setup-photon-feeder";

import { store as photonStore } from "@glimmer/dogfood/feeders/photon/store";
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
            photonStore.set({
                feeders: {
                    example: {
                        type: "photon",
                        name: "example",
                        part: null,
                        position: null,
                        rotation: 0,
                        is_enabled: true,
                        is_configured: false,
                        validation_errors: {
                            part: "part not set",
                            position: "position not set",
                            // address: "address must be greater than 0",
                            feed_distance_mm: "feed distance must be greater than 0",
                        },
                        is_confirmed: false,
                        is_exhausted: false,
                        last_feed_result: null,
                        is_ready: false,
                        initial_part_rotation: 0,
                        nozzle: "left",
                        rotation_in_tape: 0,
                        address: 1,
                        feed_distance_mm: 0,
                        is_present: false,
                        presence_result: null,
                    },
                },
            });
        },
        render() {
            return html`<df-setup-photon-feeder></df-setup-photon-feeder>`;
        },
    },
};
export default entries;
