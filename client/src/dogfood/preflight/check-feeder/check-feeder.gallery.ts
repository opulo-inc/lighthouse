/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import { store, type FeederSummary } from "./store";

import "./check-feeder";

const exampleFeeder: FeederSummary = {
    state: "initial",
    name: "example:1",
    nozzle: "left",
    position: [0, 0, 0],
    part: "example-part",
};

export default {
    initial: {
        setup() {
            store.set({ ...store.getInitial(), state: "initial", feeder: exampleFeeder });
        },
        render() {
            return html`<df-check-feeder></df-check-feeder>`;
        },
    },
    notPresent: {
        setup() {
            store.set({ ...store.getInitial(), state: "not_present", feeder: exampleFeeder });
        },
        render() {
            return html`<df-check-feeder></df-check-feeder>`;
        },
    },
    present: {
        setup() {
            store.set({
                ...store.getInitial(),
                state: "present",
                feeder: { ...exampleFeeder, state: "present" },
            });
        },
        render() {
            return html`<df-check-feeder></df-check-feeder>`;
        },
    },
    pending: {
        setup() {
            store.set({
                ...store.getInitial(),
                state: "pending",
                feeder: { ...exampleFeeder, state: "present" },
            });
        },
        render() {
            return html`<df-check-feeder></df-check-feeder>`;
        },
    },
} satisfies GalleryEntries;
