/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import type { FeederSummary } from "../check-feeder/store";
import "./check-feeders";
import { store } from "./store";

const exampleFeeder: FeederSummary = {
    state: "initial",
    name: "example:1",
    nozzle: "left",
    position: [0, 0, 0],
    part: "example-part",
};

const exampleFeeders = {
    "example:1": exampleFeeder,
    "example:2": { ...exampleFeeder, name: "example:2" },
    "example:3": { ...exampleFeeder, name: "example:3" },
};

export default {
    initial: {
        setup() {
            store.set({
                ...store.getInitial(),
                state: "initial",
                feeders: exampleFeeders,
            });
        },
        render() {
            return html`<df-check-feeders></df-check-feeders>`;
        },
    },
    preparing: {
        setup() {
            store.set({ ...store.getInitial(), state: "preparing" });
        },
        render() {
            return html`<df-check-feeders></df-check-feeders>`;
        },
    },
    prepared: {
        setup() {
            store.set({ ...store.getInitial(), state: "prepared" });
        },
        render() {
            return html`<df-check-feeders></df-check-feeders>`;
        },
    },
} satisfies GalleryEntries;
