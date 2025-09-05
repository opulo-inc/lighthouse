/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./check-mechanical-home";
import { store } from "./store";

export default {
    initial: {
        setup() {
            store.set(store.getInitial());
        },
        render() {
            return html`<df-check-mechanical-home></df-check-mechanical-home>`;
        },
    },
    prepared: {
        setup() {
            store.set({ ...store.getInitial(), state: "prepared" });
        },
        render() {
            return html`<df-check-mechanical-home></df-check-mechanical-home>`;
        },
    },
    homing: {
        setup() {
            store.set({ ...store.getInitial(), state: "homing" });
        },
        render() {
            return html`<df-check-mechanical-home></df-check-mechanical-home>`;
        },
    },
    homed: {
        setup() {
            store.set({ ...store.getInitial(), state: "homed" });
        },
        render() {
            return html`<df-check-mechanical-home></df-check-mechanical-home>`;
        },
    },
    errored: {
        setup() {
            store.set({ ...store.getInitial(), state: "errored" });
        },
        render() {
            return html`<df-check-mechanical-home></df-check-mechanical-home>`;
        },
    },
} satisfies GalleryEntries;
