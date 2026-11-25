/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/lit";

import { store as feedersStore } from "@glimmer/dogfood/feeders/store";
import { store as jobStore } from "@glimmer/dogfood/job/store";

import "./feeders";
import { store } from "./store";

const entries = {
    default: {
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
                        is_confirmed: true,
                        is_exhausted: false,
                        nozzle: "left",
                    },
                    {
                        name: "photon:2",
                        type: "photon",
                        part: "example-part",
                        position: [1, 2, 3],
                        rotation: 90,
                        is_enabled: true,
                        is_configured: true,
                        is_ready: false,
                        is_confirmed: false,
                        is_exhausted: false,
                        nozzle: "left",
                    },
                    {
                        name: "photon:3",
                        type: "photon",
                        part: "example-part",
                        position: [1, 2, 3],
                        rotation: 90,
                        is_enabled: true,
                        is_configured: false,
                        is_ready: false,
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
                    {
                        name: "other-part",
                        thickness: 1.0,
                        size: [1, 2],
                        nozzle: "left",
                        light_sensitivity: 1.0,
                        rotation_in_tape: 90,
                        use_visual_align: true,
                    },
                ],
            });

            store.set(store.getInitial());
            store.set({ state: "overview" });
        },
        render() {
            return html`<pf-feeders></pf-feeders>`;
        },
    },
};

export default entries;
