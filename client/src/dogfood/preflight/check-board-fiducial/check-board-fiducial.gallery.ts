/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./check-board-fiducial";
import { store } from "./store";

export default {
    measuring: {
        setup() {
            store.set({ ...store.getInitial(), state: "measuring" });
        },
        render() {
            return html`<df-check-board-fiducial></df-check-board-fiducial>`;
        },
    },
    measured: {
        setup() {
            store.set({ ...store.getInitial(), state: "measured" });
        },
        render() {
            return html`<df-check-board-fiducial></df-check-board-fiducial>`;
        },
    },
    pending: {
        setup() {
            store.set({ ...store.getInitial(), state: "pending" });
        },
        render() {
            return html`<df-check-board-fiducial></df-check-board-fiducial>`;
        },
    },
    pendingError: {
        setup() {
            store.set({
                ...store.getInitial(),
                state: "pending",
                result: {
                    error: {
                        message: "Example error",
                        image: null,
                        error: {
                            type: "ExampleError",
                            string: "ExampleError: example message",
                            repr: "<repr>",
                            module: "example",
                        },
                    },
                },
            });
        },
        render() {
            return html`<df-check-board-fiducial></df-check-board-fiducial>`;
        },
    },
} satisfies GalleryEntries;

export const name = "check-visual-home";
