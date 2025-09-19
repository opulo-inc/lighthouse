/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import { store, type Feeder } from "./store";

import "./check-feeder";

const exampleFeeder: Feeder = {
    name: "example:1",
    nozzle: "left",
    present: true,
    position: [0, 0, 0],
    part: "example-part",
};

export default {
    initial: {
        setup() {
            store.set({ ...store.getInitial(), state: "initial", pending: exampleFeeder });
        },
        render() {
            return html`<df-check-feeder></df-check-feeder>`;
        },
    },
    notPresent: {
        setup() {
            store.set({ ...store.getInitial(), state: "not_present", pending: { ...exampleFeeder, present: false } });
        },
        render() {
            return html`<df-check-feeder></df-check-feeder>`;
        },
    },
    present: {
        setup() {
            store.set({ ...store.getInitial(), state: "present", pending: exampleFeeder });
        },
        render() {
            return html`<df-check-feeder></df-check-feeder>`;
        },
    },
    pending: {
        setup() {
            store.set({ ...store.getInitial(), state: "pending", pending: exampleFeeder });
        },
        render() {
            return html`<df-check-feeder></df-check-feeder>`;
        },
    },
} satisfies GalleryEntries;
